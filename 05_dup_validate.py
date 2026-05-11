import pandas as pd
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path("output/tables_2023")


def _process_folder_duplicates(folder: Path):
    """Process CSV files in a folder to split duplicate area_codes."""
    results = []
    
    # Find all catcode_*.csv files (excluding already split _iteration and _dup files)
    catcode_files = sorted([
        f for f in folder.glob("catcode_*.csv")
        if "_iteration_" not in f.name and "_dup" not in f.name
    ])
    
    if not catcode_files:
        return results
    
    results.append(f"Processing duplicates: {folder.name}")
    
    for csv_file in catcode_files:
        try:
            df = pd.read_csv(csv_file)
            
            # Get area_code from first column
            area_code_series = pd.to_numeric(df.iloc[:, 0], errors="coerce")
            
            # Track which rows belong to which occurrence of each area_code
            area_code_occurrences = defaultdict(list)
            for idx, code in enumerate(area_code_series):
                if pd.notna(code):
                    area_code = int(code)
                    area_code_occurrences[area_code].append(idx)
            
            # Check if there are any duplicates
            max_occurrences = max(len(indices) for indices in area_code_occurrences.values()) if area_code_occurrences else 1
            
            if max_occurrences <= 1:
                # No duplicates
                results.append(f"\t  {csv_file.name}: No duplicates")
                continue
            
            results.append(f"\t✓ {csv_file.name}: Found duplicates (max {max_occurrences} occurrences)")
            
            # Split by occurrence number
            for occurrence_num in range(1, max_occurrences + 1):
                # Collect row indices for this occurrence
                row_indices = []
                for area_code, indices in area_code_occurrences.items():
                    if len(indices) >= occurrence_num:
                        row_indices.append(indices[occurrence_num - 1])
                
                # Sort by original index to maintain order
                row_indices.sort()
                
                if row_indices:
                    chunk_df = df.iloc[row_indices].reset_index(drop=True)
                    
                    # Generate filename
                    if occurrence_num == 1:
                        # Keep original file name for first occurrence
                        output_path = csv_file
                    else:
                        base_name = csv_file.stem
                        new_name = f"{base_name}_dup{occurrence_num}.csv"
                        output_path = csv_file.parent / new_name
                    
                    chunk_df.to_csv(output_path, index=False)
                    results.append(f"\t\t→ {output_path.name} ({len(chunk_df)} rows, occurrence {occurrence_num})")
            
        except Exception as e:
            results.append(f"\t✗ Error processing {csv_file.name}: {e}")
    
    return results


def split_duplicate_area_codes(root: Path | str = ROOT, max_workers: int = 32):
    """
    Process CSV files in each subfolder.
    Split rows with duplicate area_codes into separate _dupNN.csv files.
    """
    root = Path(root)
    
    folders = [folder for folder in sorted(root.iterdir()) if folder.is_dir()]
    if not folders:
        return
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {executor.submit(_process_folder_duplicates, folder): folder for folder in folders}
        for future in as_completed(future_map):
            folder = future_map[future]
            try:
                for line in future.result():
                    print(line)
            except Exception as exc:
                print(f"Processing failed for {folder.name}: {exc}")



split_duplicate_area_codes()
