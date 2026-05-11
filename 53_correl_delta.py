from pathlib import Path
from typing import Iterable

import pandas as pd
from scipy.stats import pearsonr

ROOT = Path("output_delta/tables_delta")
BIRTHRATE_DELTA_FILE = Path("sample/table_birthrate_delta.csv")
AREA_FILE = Path("sample/table_area.csv")
POPULATION_FILE = Path("sample/table_population_2023.csv")
OUTPUT_FILE = Path("output_delta/correl_delta/correlation_results.csv")
MIN_N = 20
MIN_ABS_CORRELATION = 0.4
CHUNK_SIZE = 100


def load_numeric_series(csv_path: Path, value_column: str = "delta") -> pd.DataFrame:
    """Load a CSV and return area_code/value pairs as numeric rows."""
    df = pd.read_csv(csv_path)

    if "area_code" not in df.columns:
        raise ValueError(f"{csv_path} does not contain area_code column")
    if value_column not in df.columns:
        raise ValueError(f"{csv_path} does not contain {value_column} column")

    df = df[["area_code", value_column]].copy()
    df.columns = ["area_code", "delta"]
    df["area_code"] = pd.to_numeric(df["area_code"], errors="coerce")
    df["delta"] = pd.to_numeric(df["delta"], errors="coerce")
    df = df.dropna(subset=["area_code", "delta"])
    df["area_code"] = df["area_code"].astype(int)
    return df


def collapse_duplicate_area_codes(df: pd.DataFrame) -> pd.DataFrame:
    """If a CSV has duplicate area_code rows, average values per area_code."""
    if df.empty:
        return df
    return df.groupby("area_code", as_index=False)["delta"].mean()


def iter_delta_files(root: Path) -> Iterable[Path]:
    """Iterate over all delta.csv files in table_* folders."""
    for path in root.rglob("delta.csv"):
        yield path


def build_reference_series(csv_path: Path, value_column: str = "value") -> pd.DataFrame:
    """Load a reference table such as area or population and collapse duplicate area_code rows."""
    df = pd.read_csv(csv_path)
    
    if "area_code" not in df.columns:
        raise ValueError(f"{csv_path} does not contain area_code column")
    if value_column not in df.columns:
        raise ValueError(f"{csv_path} does not contain {value_column} column")
    
    df = df[["area_code", value_column]].copy()
    df["area_code"] = pd.to_numeric(df["area_code"], errors="coerce")
    df[value_column] = pd.to_numeric(df[value_column], errors="coerce")
    df = df.dropna(subset=["area_code", value_column])
    df["area_code"] = df["area_code"].astype(int)
    
    if df.empty:
        return df
    return df.groupby("area_code", as_index=False)[value_column].mean()


def compute_single_correlation(base_df: pd.DataFrame, target_df: pd.DataFrame, target_name: str):
    merged = base_df.merge(target_df, on="area_code", how="inner")
    merged = merged.dropna(subset=["birthrate_delta", "delta"])

    if len(merged) <= MIN_N:
        return {
            "target": target_name,
            "n": len(merged),
            "correlation": None,
            "p_value": None,
            "note": "insufficient matched rows",
        }

    corr, p_value = pearsonr(merged["birthrate_delta"], merged["delta"])

    if abs(corr) < MIN_ABS_CORRELATION:
        return {
            "target": target_name,
            "n": len(merged),
            "correlation": None,
            "p_value": None,
            "note": f"abs(correlation) < {MIN_ABS_CORRELATION}",
        }

    return {
        "target": target_name,
        "n": len(merged),
        "correlation": corr,
        "p_value": p_value,
        "note": "",
    }


def compute_correlations(
    birthrate_delta_file: Path = BIRTHRATE_DELTA_FILE,
    area_file: Path = AREA_FILE,
    population_file: Path = POPULATION_FILE,
    root: Path = ROOT,
    output_file: Path = OUTPUT_FILE,
):
    # Load birthrate delta
    base_df = load_numeric_series(birthrate_delta_file, value_column="value")
    base_df = base_df.rename(columns={"delta": "birthrate_delta"})

    # Load area reference data
    area_df = build_reference_series(area_file)

    # Load population reference data
    population_df = build_reference_series(population_file)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    buffer = []
    chunk_index = 1

    def flush_buffer() -> None:
        nonlocal buffer, chunk_index
        if not buffer:
            return

        chunk_df = pd.DataFrame(buffer)
        chunk_output_file = output_file.with_name(f"{output_file.stem}_{chunk_index:04d}{output_file.suffix}")
        chunk_df.to_csv(chunk_output_file, index=False, encoding="utf-8-sig")
        print(f"Saved: {chunk_output_file}")
        buffer = []
        chunk_index += 1

    for csv_path in sorted(iter_delta_files(root)):
        try:
            target_df = load_numeric_series(csv_path, value_column="delta")

            raw_result = compute_single_correlation(base_df, target_df, "raw")

            area_result = compute_single_correlation(
                base_df,
                target_df.merge(area_df, on="area_code", how="inner", suffixes=("", "_area"))
                .assign(delta=lambda frame: frame["delta"] / frame["value"])
                [["area_code", "delta"]],
                "per_area",
            )

            population_result = compute_single_correlation(
                base_df,
                target_df.merge(population_df, on="area_code", how="inner", suffixes=("", "_population"))
                .assign(delta=lambda frame: frame["delta"] / frame["value"])
                [["area_code", "delta"]],
                "per_population",
            )

            for result in (raw_result, area_result, population_result):
                if result["correlation"] is None:
                    continue
                buffer.append(
                    {
                        "file": str(csv_path),
                        **result,
                    }
                )
                if len(buffer) >= CHUNK_SIZE:
                    flush_buffer()
        except Exception as exc:
            print(f"Error processing {csv_path}: {exc}")

    flush_buffer()

    if chunk_index == 1:
        print("No results to save")

    print(f"Processed files: {chunk_index - 1}")
    return None


compute_correlations()
