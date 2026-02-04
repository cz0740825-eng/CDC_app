# Name: Chen Zixuan
# Admin No.: G2500752C

import os
import glob
from datetime import datetime
import pandas as pd
import loadData 

# File path configuration
BANK_PATH = os.path.join("Data", "Fix", "BankCode.csv")
MERCHANT_PATH = os.path.join("Data", "Simulated", "Merchant_Data.csv")
REDEMPTIONS_DIR = os.path.join("Data", "Simulated", "Redemptions_Data")
OUTPUT_DIR = os.path.join("Data", "Output", "Reimbursements")

def ensure_output_directory(folder_path: str) -> None:
    """Create output directory if it doesn't exist"""
    os.makedirs(folder_path, exist_ok=True)

def find_redemption_files_by_date(date_yyyymmdd: str) -> list[str]:
    """
    Find all redemption data files for a specific date
    File naming format: RedeemYYYYMMDDHH.csv
    """
    pattern = os.path.join(REDEMPTIONS_DIR, f"Redeem{date_yyyymmdd}??.csv")
    files = sorted(glob.glob(pattern))
    return files

def generate_reimbursement_data(date_yyyymmdd: str, reimbursement_date: str | None = None) -> None:
    """
    Main function to process redemption data and generate reimbursement files
    
    Args:
        date_yyyymmdd: Transaction date (format: YYYYMMDD)
        reimbursement_date: Reimbursement date, defaults to current date
    """
    ensure_output_directory(OUTPUT_DIR)

    # Load base data
    bank_data = loadData.load_financial_codes(BANK_PATH)
    merchant_data = loadData.load_vendor_information(MERCHANT_PATH)

    if bank_data is None or merchant_data is None:
        print("[Error] Failed to load BankCode or Merchant data.")
        return

    # Build fast lookup indexes
    merchant_lookup = loadData.create_vendor_reference(merchant_data)
    swift_mapping = loadData.create_swift_code_mapping(bank_data)

    # Set reimbursement date
    if reimbursement_date is None:
        reimbursement_date = datetime.now().strftime("%Y%m%d")

    # Find and process all redemption files for target date
    redemption_files = find_redemption_files_by_date(date_yyyymmdd)
    if not redemption_files:
        print(f"[Error] No redemption files found for date {date_yyyymmdd} in {REDEMPTIONS_DIR}")
        return

    print(f"Found {len(redemption_files)} redemption files for date {date_yyyymmdd}")

    # Combine transaction totals from all files
    combined_totals = {}  # (Merchant_ID, Transaction_Date) -> total amount

    for file_path in redemption_files:
        print(f"Processing file: {os.path.basename(file_path)}")
        transactions_df = loadData.import_cdc_transactions(file_path)
        
        if transactions_df is None or transactions_df.empty:
            print(f"  Warning: File {file_path} has no data or failed to load")
            continue

        # Build transaction index for this file
        file_index = loadData.build_transaction_summary_index(transactions_df)
        
        # Merge into combined index
        for key, amount in file_index.items():
            combined_totals[key] = combined_totals.get(key, 0.0) + amount

    if not combined_totals:
        print("Warning: No valid transaction data found for reimbursement")
        return

    # Generate reimbursement data grouped by SWIFT code
    reimbursement_groups = {}  # swift_code -> list of reimbursement records

    for (merchant_id, transaction_date), total_amount in combined_totals.items():
        merchant_info = merchant_lookup.get(merchant_id)
        
        if not merchant_info:
            print(f"Warning: Merchant {merchant_id} not found, skipping")
            continue

        bank_code = str(merchant_info.get("Bank_Code", "")).strip()
        branch_code = str(merchant_info.get("Branch_Code", "")).strip()

        # Normalize branch code to 3 digits
        if branch_code.isdigit():
            normalized_branch = branch_code.zfill(3)
        else:
            normalized_branch = branch_code

        # Find SWIFT code
        swift_code = swift_mapping.get((bank_code, normalized_branch), "")
        if not swift_code:
            # Try original branch code
            swift_code = swift_mapping.get((bank_code, branch_code), "")
        
        if not swift_code:
            swift_code = "UNKNOWN"
            print(f"Warning: No SWIFT code found for merchant {merchant_id} with bank code {bank_code}/{branch_code}")

        # Build reimbursement record
        reimbursement_record = {
            "Merchant_ID": merchant_id,
            "Merchant_Name": merchant_info.get("Merchant_Name", ""),
            "Reimburse_ID": f"RB_{merchant_id}_{date_yyyymmdd}",
            "Reimburse_Date": reimbursement_date,
            "Transaction_Date": transaction_date,
            "Amount_Reimbursed": f"${total_amount:.2f}",
            "Bank_Account": merchant_info.get("Account_Number", ""),
            "Bank_Code": bank_code,
            "Branch_Code": branch_code,
            "SWIFT_Code": swift_code,
            "Remarks": "CDC Voucher Redemption"
        }

        reimbursement_groups.setdefault(swift_code, []).append(reimbursement_record)

    # Generate separate reimbursement file for each SWIFT code
    total_records = 0
    for swift_code, records in reimbursement_groups.items():
        output_filename = f"{swift_code}_{reimbursement_date}_01.csv"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        
        reimbursement_df = pd.DataFrame(records)
        reimbursement_df.to_csv(output_path, index=False)
        
        print(f"[Complete] Generated reimbursement file: {output_path} | Records: {len(records)}")
        total_records += len(records)

    print(f"\n[Summary] Processing completed:")
    print(f"  - Transaction Date: {date_yyyymmdd}")
    print(f"  - Reimbursement Date: {reimbursement_date}")
    print(f"  - Merchants Processed: {len(combined_totals)}")
    print(f"  - Total Reimbursement Records: {total_records}")
    print(f"  - Output Files Generated: {len(reimbursement_groups)}")
    print(f"  - Output Directory: {OUTPUT_DIR}")

def display_processing_summary(date_yyyymmdd: str) -> None:
    """
    Display processing summary for testing and verification
    """
    bank_data = loadData.load_financial_codes(BANK_PATH)
    merchant_data = loadData.load_vendor_information(MERCHANT_PATH)
    redemption_files = find_redemption_files_by_date(date_yyyymmdd)

    print("=== Processing Summary ===")
    print(f"Target Date: {date_yyyymmdd}")
    print(f"Bank Data: {'Loaded' if bank_data is not None else 'Not Loaded'}")
    print(f"Merchant Data: {'Loaded' if merchant_data is not None else 'Not Loaded'}")
    print(f"Redemption Files Found: {len(redemption_files)}")
    
    if redemption_files:
        print("File List:")
        for file_path in redemption_files:
            print(f"  - {os.path.basename(file_path)}")

# Example usage
if __name__ == "__main__":
    # Example: Generate reimbursement for transactions on 20251202
    target_date = "20251202"
    
    # Display processing summary
    display_processing_summary(target_date)
    
    # Execute main processing workflow
    print("\nStarting reimbursement data processing...")
    generate_reimbursement_data(
        date_yyyymmdd=target_date,
        reimbursement_date="20251203"  
    )