import pandas as pd
from pathlib import Path
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

ROOT = Path("output/tables_2023")

def _process_folder(folder: Path):
    """Process catcode_*.csv files in a single folder."""
    results = []

    # Find all catcode_*.csv files
    catcode_files = sorted([f for f in folder.glob("catcode_*.csv")])

    if not catcode_files:
        return results

    results.append(f"Processing: {folder.name}")

    for csv_file in catcode_files:
        # Read CSV
        df = pd.read_csv(csv_file)
        area_code_series = pd.to_numeric(df.iloc[:, 0], errors="coerce")

        # Remove invalid rows from the source CSV first
        valid_mask = area_code_series.between(1, 47) & area_code_series.notna()
        invalid_count = int((~valid_mask).sum())
        if invalid_count > 0:
            invalid_codes = sorted(set(area_code_series[~valid_mask].dropna().astype(int).tolist()))
            results.append(f"\t✗ Removing {invalid_count} invalid rows: {invalid_codes}")
            df = df.loc[valid_mask].copy()
            df.to_csv(csv_file, index=False)
            area_code_series = pd.to_numeric(df.iloc[:, 0], errors="coerce")

        area_codes = area_code_series.dropna().astype(int).tolist()  # 1st column (area_code)

        # Validate: only 1-47 allowed
        unique_codes = set(area_codes)
        invalid = [x for x in unique_codes if x not in range(1, 48)]
        missing = [x for x in range(1, 48) if x not in unique_codes]

        if invalid:
            results.append(f"\t✗ Contains invalid area_codes after cleanup: {sorted(invalid)}")
            if missing:
                results.append(f"\t\tMissing codes: {sorted(missing)}")
            results.append(f"\t\tValid codes present: {sorted([x for x in unique_codes if x in range(1, 48)])}")
            continue

        if missing:
            results.append(f"\t✗ Missing area_codes: {sorted(missing)}")
            results.append(f"\t\tValid codes present: {sorted(unique_codes)}")
            if len(missing) > 18:
                csv_file.unlink()
                results.append(f"\t\tDeleted original due to too many missing codes: {csv_file.name}")
            continue

        # Detect repetition: check if pattern 1~47 repeats
        repeating_pattern = []
        if len(area_codes) >= 53:
            for start_idx in range(0, len(area_codes) - 46):
                window = area_codes[start_idx : start_idx + 47]
                if window == list(range(1, 48)):
                    repeating_pattern = window
                    break

        if not repeating_pattern:
            # print(f"    ✓ No repetition detected (valid 1-47 sequence or single group)")
            continue

        # Split by repeating pattern
        results.append(
            f"\t✓ Repetition detected: splitting into {len(area_codes) // 47 + (1 if len(area_codes) % 47 else 0)} files"
        )

        iteration = 0
        for i in range(0, len(df), 47):
            chunk = df.iloc[i : i + 47]

            # Generate new filename: catcode_*_iteration_N.csv
            base_name = csv_file.stem  # e.g. "catcode_01_02_03"
            new_name = f"{base_name}_iteration_{iteration}.csv"
            new_path = csv_file.parent / new_name

            chunk.to_csv(new_path, index=False)
            results.append(f"\t\t\t→ {new_name} ({len(chunk)} rows)")

            iteration += 1

        # Delete original file
        csv_file.unlink()
        results.append(f"\t\t\t✗ Deleted original: {csv_file.name}")

    return results


def split_catcode_csv_by_repetition(root: Path | str = ROOT, max_workers: int | None = None):
    """
    Process catcode_*.csv files in each subfolder.
    Check if area_code (col 1) contains values 1-47 repeated.
    If repeating pattern found: split into separate files by iteration, delete original.
    Invalid rows whose area_code is outside 1-47 are removed from the source CSV first.
    """
    root = Path(root)

    folders = [folder for folder in sorted(root.iterdir()) if folder.is_dir()]
    if not folders:
        return

    worker_count = 32

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        future_map = {executor.submit(_process_folder, folder): folder for folder in folders}
        for future in as_completed(future_map):
            folder = future_map[future]
            try:
                for line in future.result():
                    print(line)
            except Exception as exc:
                print(f"Processing failed for {folder.name}: {exc}")


# --- Usage: run interactively in notebook ---
split_catcode_csv_by_repetition()