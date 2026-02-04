# Name: Chen Zixuan
# Admin No.: G2500752C

import pandas as pd
import glob
import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import loadData
from Algorithms.algorithms_pandas_calculation import compute_daily_merchant_totals
from Algorithms.algorithms_dict_calculation import process_merchant_transactions

def load_redemption_files(target_date):
    file_pattern = os.path.join("Data", "Simulated", "Redemptions_Data", f"Redeem{target_date}??.csv")
    file_list = sorted(glob.glob(file_pattern))
    
    data_frames = []
    for file_path in file_list:
        data_frame = loadData.import_cdc_transactions(file_path)
        if data_frame is not None and not data_frame.empty:
            data_frames.append(data_frame)
    
    if not data_frames:
        return pd.DataFrame()
    
    return pd.concat(data_frames, ignore_index=True)

def measure_performance(function, *arguments, repetitions=5):
    best_time = float("inf")
    for _ in range(repetitions):
        start_time = time.perf_counter()
        _ = function(*arguments)
        end_time = time.perf_counter()
        best_time = min(best_time, end_time - start_time)
    return best_time

if __name__ == "__main__":
    test_date = "20251202"
    
    redemption_data = load_redemption_files(test_date)
    print(f"[Info] Loaded redemption data for {test_date}: records={len(redemption_data)}")
    
    if redemption_data.empty:
        print("[Error] No data found. Verify file paths and date format.")
        sys.exit(1)
    
    pandas_time = measure_performance(compute_daily_merchant_totals, redemption_data, repetitions=10)
    dict_time = measure_performance(process_merchant_transactions, redemption_data, repetitions=10)
    
    print("\n[Performance Comparison]")
    print(f"Pandas aggregation method: {pandas_time:.6f} seconds")
    print(f"Dictionary aggregation method: {dict_time:.6f} seconds")