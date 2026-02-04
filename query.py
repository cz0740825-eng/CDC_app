# Name: Chen Zixuan
# Admin No.: G2500752C

import os
import re
import glob
import pandas as pd
from datetime import datetime
from typing import Dict, Tuple, Optional, List, Any
import loadData


class SystemConfiguration:
    REDEMPTION_DATA_FOLDER = os.path.join("Data", "Simulated", "Redemptions_Data")
    REIMBURSEMENT_DATA_FOLDER = os.path.join("Data", "Output", "Reimbursements")
    AUDIT_REPORTS_FOLDER = os.path.join("Data", "Output", "Audit_reports")


class DatePatternValidator:
    COMPACT_FORMAT = re.compile(r"^\d{8}$")
    STANDARD_FORMAT = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def initialize_directories():
    os.makedirs(SystemConfiguration.AUDIT_REPORTS_FOLDER, exist_ok=True)


def standardize_merchant_id(input_id: str) -> str:
    return str(input_id).strip().upper()


def process_date_input(user_date: str) -> Tuple[str, str]:
    cleaned_date = str(user_date).strip()

    if DatePatternValidator.COMPACT_FORMAT.match(cleaned_date):
        year_part = cleaned_date[0:4]
        month_part = cleaned_date[4:6]
        day_part = cleaned_date[6:8]
        return cleaned_date, f"{year_part}-{month_part}-{day_part}"

    if DatePatternValidator.STANDARD_FORMAT.match(cleaned_date):
        parsed_date = datetime.strptime(cleaned_date, "%Y-%m-%d")
        return parsed_date.strftime("%Y%m%d"), cleaned_date

    raise ValueError("Date format not recognized. Use YYYYMMDD or YYYY-MM-DD.")


def collect_hourly_redemption_files(compact_date: str) -> List[str]:
    search_pattern = os.path.join(SystemConfiguration.REDEMPTION_DATA_FOLDER, f"Redeem{compact_date}??.csv")
    return sorted(glob.glob(search_pattern))


def compile_daily_redemption_data(compact_date: str) -> Dict[Tuple[str, str], float]:
    hourly_files = collect_hourly_redemption_files(compact_date)
    if not hourly_files:
        return {}

    daily_totals = {}

    for file_path in hourly_files:
        transaction_data = loadData.import_cdc_transactions(file_path)
        if transaction_data is None or transaction_data.empty:
            continue

        merchant_date_index = loadData.build_transaction_summary_index(transaction_data)
        for key, amount in merchant_date_index.items():
            daily_totals[key] = daily_totals.get(key, 0.0) + float(amount)

    return daily_totals


def extract_numeric_value(currency_input: Any) -> float:
    if currency_input is None:
        return 0.0
    text_value = str(currency_input).strip()
    text_value = re.sub(r"[^0-9.\-]", "", text_value)
    try:
        return float(text_value) if text_value != "" else 0.0
    except ValueError:
        return 0.0


def normalize_date_format(date_input: Any) -> str:
    if date_input is None:
        return ""
    date_text = str(date_input).strip()

    date_formats = ["%Y-%m-%d", "%Y/%m/%d", "%Y/%m/%d", "%Y/%m/%d"]
    for fmt in date_formats:
        try:
            return datetime.strptime(date_text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass

    try:
        normalized = date_text.replace("-", "/")
        parts = normalized.split("/")
        if len(parts) == 3:
            year = int(parts[0])
            month = int(parts[1])
            day = int(parts[2])
            return f"{year:04d}-{month:02d}-{day:02d}"
    except Exception:
        return ""

    return ""


def locate_reimbursement_entries(merchant_id: str, target_date: str) -> pd.DataFrame:
    file_pattern = os.path.join(SystemConfiguration.REIMBURSEMENT_DATA_FOLDER, "*.csv")
    reimbursement_files = sorted(glob.glob(file_pattern))
    if not reimbursement_files:
        return pd.DataFrame()

    found_entries = []

    for file_path in reimbursement_files:
        try:
            df = pd.read_csv(file_path, dtype=str)
            df.columns = [col.strip() for col in df.columns]

            if "Merchant_ID" not in df.columns or "Transaction_Date" not in df.columns:
                continue

            df["Merchant_ID"] = df["Merchant_ID"].astype(str).str.strip().str.upper()
            df["_NORMALIZED_DATE"] = df["Transaction_Date"].apply(normalize_date_format)

            matching_rows = df[
                (df["Merchant_ID"] == merchant_id) & 
                (df["_NORMALIZED_DATE"] == target_date)
            ].copy()

            if not matching_rows.empty:
                matching_rows["_SOURCE_FILE"] = os.path.basename(file_path)
                found_entries.append(matching_rows)

        except Exception:
            continue

    if not found_entries:
        return pd.DataFrame()

    combined_data = pd.concat(found_entries, ignore_index=True)
    return combined_data


def run_audit_analysis():
    print("=== Merchant Transaction Audit System ===")
    print("Enter Merchant ID and Transaction Date (YYYYMMDD or YYYY-MM-DD).")
    print("Type 'exit' to quit the program.\n")

    initialize_directories()

    while True:
        merchant_input = input("Merchant ID: ").strip()
        if merchant_input.lower() in ["exit", "quit", "q"]:
            print("Program terminated.")
            break

        date_input = input("Transaction Date (YYYYMMDD or YYYY-MM-DD): ").strip()
        if date_input.lower() in ["exit", "quit", "q"]:
            print("Program terminated.")
            break

        try:
            merchant_id = standardize_merchant_id(merchant_input)
            compact_date, standard_date = process_date_input(date_input)
        except ValueError as e:
            print(f"Input error: {e}\n")
            continue

        redemption_data = compile_daily_redemption_data(compact_date)
        redemption_amount = redemption_data.get((merchant_id, standard_date), None)

        reimbursement_data = locate_reimbursement_entries(merchant_id, standard_date)

        reimbursement_total = 0.0
        if not reimbursement_data.empty and "Amount_Reimbursed" in reimbursement_data.columns:
            reimbursement_total = sum(extract_numeric_value(amt) for amt in reimbursement_data["Amount_Reimbursed"].tolist())

        result_status = "UNKNOWN"
        if redemption_amount is None:
            result_status = "NO_REDEMPTION_DATA"
        elif reimbursement_data.empty:
            result_status = "NO_REIMBURSEMENT_DATA"
        else:
            redemption_val = float(redemption_amount) if redemption_amount is not None else 0.0
            if abs(redemption_val - reimbursement_total) < 1e-6:
                result_status = "MATCH"
            else:
                result_status = "MISMATCH"

        print("\n--- Analysis Results ---")
        print(f"Merchant ID:           {merchant_id}")
        print(f"Transaction Date:     {standard_date} (input: {date_input})")
        redemption_display = 0.0 if redemption_amount is None else float(redemption_amount)
        print(f"Redemption Total:     {redemption_display:.2f}")
        print(f"Reimbursement Total:  {float(reimbursement_total):.2f}")
        print(f"Result Status:        {result_status}")

        if not reimbursement_data.empty:
            print("\nFound Reimbursement Records:")
            columns_to_show = [col for col in ["Merchant_ID", "Merchant_Name", "Reimburse_ID", "Reimburse_Date",
                                             "Transaction_Date", "Amount_Reimbursed", "Bank_Account", "_SOURCE_FILE"]
                             if col in reimbursement_data.columns]
            print(reimbursement_data[columns_to_show].head(20).to_string(index=False))
        else:
            print("\nFound Reimbursement Records: None")

        output_records = [{
            "Merchant_ID": merchant_id,
            "Transaction_Date": standard_date,
            "Redeemed_Total": 0.0 if redemption_amount is None else float(redemption_amount),
            "Reimbursed_Total": float(reimbursement_total),
            "Status": result_status,
            "Generated_At": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }]

        if not reimbursement_data.empty:
            for _, row in reimbursement_data.iterrows():
                output_records.append({
                    "Merchant_ID": merchant_id,
                    "Transaction_Date": standard_date,
                    "Redeemed_Total": 0.0 if redemption_amount is None else float(redemption_amount),
                    "Reimbursed_Total": float(reimbursement_total),
                    "Status": result_status,
                    "Reimburse_ID": row.get("Reimburse_ID", ""),
                    "Reimburse_Date": row.get("Reimburse_Date", ""),
                    "Amount_Reimbursed": row.get("Amount_Reimbursed", ""),
                    "Bank_Account": row.get("Bank_Account", ""),
                    "Source_File": row.get("_SOURCE_FILE", "")
                })

        filename = f"Audit_{merchant_id}_{compact_date}.csv"
        filepath = os.path.join(SystemConfiguration.AUDIT_REPORTS_FOLDER, filename)
        pd.DataFrame(output_records).to_csv(filepath, index=False)

        print(f"\nReport saved: {filepath}\n")


if __name__ == "__main__":
    run_audit_analysis()