#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Process delta calculations for 2013-2023 data
- Check if both 2013.csv and 2023.csv exist in each table folder
- Delete folders that don't have both files
- Calculate delta (2023 - 2013) and output as delta.csv
- Use multiprocessing for parallel processing
"""

import os
import pandas as pd
from pathlib import Path
from multiprocessing import Pool, Manager
import shutil
from tqdm import tqdm
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

TABLES_DELTA_DIR = Path("output_delta/tables_delta")


def process_table_folder(args):
    """
    Process a single table folder:
    1. Check if both 2013.csv and 2023.csv exist
    2. Delete folder if not both exist
    3. Calculate delta and save as delta.csv
    """
    folder_path, results_dict = args
    folder_name = folder_path.name
    
    try:
        file_2013 = folder_path / "2013.csv"
        file_2023 = folder_path / "2023.csv"
        
        # Check if both files exist
        if not file_2013.exists():
            # Delete the folder if both files don't exist
            logger.warning(f"Deleting {folder_name}: missing 2013.csv")
            shutil.rmtree(folder_path)
            results_dict[folder_name] = {
                'status': 'deleted',
                'reason': 'missing one or both csv files'
            }
            return
        elif not file_2023.exists():
            logger.warning(f"Deleting {folder_name}: missing 2023.csv")
            shutil.rmtree(folder_path)
            results_dict[folder_name] = {
                'status': 'deleted',
                'reason': 'missing one or both csv files'
            }
            return
        
        # Read both CSV files
        df_2013 = pd.read_csv(file_2013)
        df_2023 = pd.read_csv(file_2023)
        
        # Merge on area_code and calculate delta
        df_merged = pd.merge(df_2013, df_2023, on='area_code', suffixes=('_2013', '_2023'))
        
        # Check if value columns exist
        if 'value_2013' not in df_merged.columns or 'value_2023' not in df_merged.columns:
            logger.error(f"Skipping {folder_name}: unexpected column structure")
            results_dict[folder_name] = {
                'status': 'skipped',
                'reason': 'unexpected column structure'
            }
            return
        
        # Calculate delta
        df_delta = df_merged[['area_code']].copy()
        df_delta['delta'] = df_merged['value_2023'] - df_merged['value_2013']
        
        # Save delta.csv
        delta_file = folder_path / "delta.csv"
        df_delta.to_csv(delta_file, index=False)
        
        logger.info(f"Processed {folder_name}: {len(df_delta)} records")
        results_dict[folder_name] = {
            'status': 'success',
            'records': len(df_delta)
        }
        
    except Exception as e:
        logger.error(f"Error processing {folder_name}: {str(e)}")
        results_dict[folder_name] = {
            'status': 'error',
            'error': str(e)
        }


def main():
    """Main processing function"""
    
    if not TABLES_DELTA_DIR.exists():
        logger.error(f"Directory not found: {TABLES_DELTA_DIR}")
        return
    
    # Get all table folders
    table_folders = sorted([
        d for d in TABLES_DELTA_DIR.iterdir() 
        if d.is_dir() and d.name.startswith('table_')
    ])
    
    logger.info(f"Found {len(table_folders)} table folders")
    
    if len(table_folders) == 0:
        logger.warning("No table folders found")
        return
    
    # Use multiprocessing to process folders in parallel
    with Manager() as manager:
        results_dict = manager.dict()
        
        # Prepare arguments
        args_list = [(folder, results_dict) for folder in table_folders]
        
        # Process in parallel
        num_processes = min(os.cpu_count() or 1, len(table_folders))
        logger.info(f"Starting parallel processing with {num_processes} processes")
        
        with Pool(processes=num_processes) as pool:
            # Use imap_unordered for better progress display
            list(tqdm(
                pool.imap_unordered(process_table_folder, args_list),
                total=len(args_list),
                desc="Processing folders"
            ))
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("PROCESSING SUMMARY")
        logger.info("="*60)
        
        success_count = sum(1 for r in results_dict.values() if r['status'] == 'success')
        deleted_count = sum(1 for r in results_dict.values() if r['status'] == 'deleted')
        skipped_count = sum(1 for r in results_dict.values() if r['status'] == 'skipped')
        error_count = sum(1 for r in results_dict.values() if r['status'] == 'error')
        
        logger.info(f"Successfully processed: {success_count}")
        logger.info(f"Deleted (missing files): {deleted_count}")
        logger.info(f"Skipped (errors): {skipped_count}")
        logger.info(f"Errors: {error_count}")
        logger.info("="*60)
        
        # Show errors if any
        if error_count > 0:
            logger.info("\nERRORS:")
            for name, result in sorted(results_dict.items()):
                if result['status'] == 'error':
                    logger.info(f"  {name}: {result['error']}")


if __name__ == "__main__":
    main()
