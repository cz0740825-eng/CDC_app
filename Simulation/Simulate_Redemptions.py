# Name: Chen Zixuan
# Admin No.: G2500752C

import argparse
import os
import random
from datetime import datetime
import pandas as pd

DEFAULT_MERCHANT_PATH = os.path.join("Data", "Simulated", "Merchant_Data.csv")
DEFAULT_OUT_DIR = os.path.join("Data", "Simulated", "Redemptions_Data")

DENOMINATIONS = [2, 5, 10]
STATUS_OPTIONS = ["Completed", "Pending"]

def create_directory(path):
    os.makedirs(path, exist_ok=True)

def load_merchant_data(file_path):
    df = pd.read_csv(file_path)
    df.columns = [col.strip() for col in df.columns]
    required_cols = ["Merchant_ID", "Merchant_Name"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing columns: {missing_cols}")
    df["Merchant_ID"] = df["Merchant_ID"].astype(str).str.strip()
    df = df[df["Merchant_ID"] != ""]
    if df.empty:
        raise ValueError("No valid merchant data found")
    return df

def generate_household_id():
    return "H" + "".join(random.choices("0123456789", k=11))

def create_voucher_code(sequence):
    return f"V{sequence:07d}"

def generate_timestamp(date_str, hour_val):
    dt_obj = datetime.strptime(date_str, "%Y%m%d")
    y, m, d = dt_obj.year, dt_obj.month, dt_obj.day
    min_val = random.randint(0, 59)
    sec_val = random.randint(0, 59)
    return f"{y:04d}-{m:02d}-{d:02d}-{hour_val:02d}{min_val:02d}{sec_val:02d}"

def produce_hourly_data(merchant_df, target_date, hour_num, transactions_per_hour, max_vouchers, start_tx_seq, start_voucher_seq):
    data_rows = []
    current_tx_seq = start_tx_seq
    current_voucher_seq = start_voucher_seq
    
    available_merchants = merchant_df["Merchant_ID"].tolist()
    
    for _ in range(transactions_per_hour):
        transaction_id = f"TX{current_tx_seq:06d}"
        current_tx_seq += 1
        
        household = generate_household_id()
        merchant = random.choice(available_merchants)
        timestamp = generate_timestamp(target_date, hour_num)
        
        voucher_count = random.randint(1, max_vouchers)
        chosen_denominations = [random.choice(DENOMINATIONS) for _ in range(voucher_count)]
        total_value = sum(chosen_denominations)
        
        status = random.choices(STATUS_OPTIONS, weights=[0.85, 0.15], k=1)[0]
        
        for idx in range(voucher_count):
            voucher = create_voucher_code(current_voucher_seq)
            current_voucher_seq += 1
            
            note = "Final denomination" if idx == voucher_count - 1 else f"Voucher {idx + 1}"
            
            denom_str = f"${chosen_denominations[idx]:.2f}"
            amount_str = f"${total_value:.2f}"
            
            data_rows.append({
                "Transaction_ID": transaction_id,
                "Household_ID": household,
                "Merchant_ID": merchant,
                "Transaction_Date_Time": timestamp,
                "Voucher_Code": voucher,
                "Denomination_Used": denom_str,
                "Amount_Redeemed": amount_str,
                "Payment_Status": status,
                "Remarks": note
            })
    
    return data_rows, current_tx_seq, current_voucher_seq

def execute_main():
    parser = argparse.ArgumentParser(description="Generate redemption data files")
    parser.add_argument("--merchant_path", default=DEFAULT_MERCHANT_PATH)
    parser.add_argument("--out_dir", default=DEFAULT_OUT_DIR)
    parser.add_argument("--date", default="20251202")
    parser.add_argument("--tx_per_hour", type=int, default=200)
    parser.add_argument("--max_vouchers_per_tx", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    
    random.seed(args.seed)
    merchant_data = load_merchant_data(args.merchant_path)
    create_directory(args.out_dir)
    
    tx_sequence = 1001
    voucher_sequence = 1
    
    for hour in range(24):
        records, tx_sequence, voucher_sequence = produce_hourly_data(
            merchant_data, args.date, hour, args.tx_per_hour, 
            args.max_vouchers_per_tx, tx_sequence, voucher_sequence
        )
        
        filename = f"Redeem{args.date}{hour:02d}.csv"
        full_path = os.path.join(args.out_dir, filename)
        
        output_df = pd.DataFrame(records)
        output_df.to_csv(full_path, index=False)
        print(f"Generated: {full_path} | Records: {len(output_df)}")
    
    print(f"Completed: 24 files created in {args.out_dir}")

if __name__ == "__main__":
    execute_main()