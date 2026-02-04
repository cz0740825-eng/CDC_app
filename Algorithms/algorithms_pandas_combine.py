# Name: Chen Zixuan
# Admin No.: G2500752C

import pandas as pd

def enhance_merchant_records(merchant_data, bank_data):
    if merchant_data is None or merchant_data.empty:
        return pd.DataFrame()

    if bank_data is None or bank_data.empty:
        result_data = merchant_data.copy()
        result_data["SWIFT_Code"] = "UNKNOWN"
        return result_data

    merchant_clean = merchant_data.copy()
    bank_clean = bank_data.copy()

    merchant_clean["Bank_Code"] = merchant_clean["Bank_Code"].astype(str).str.strip()
    merchant_clean["Branch_Code"] = merchant_clean["Branch_Code"].astype(str).str.strip().str.zfill(3)

    bank_clean["Bank_Code"] = bank_clean["Bank_Code"].astype(str).str.strip()
    bank_clean["Branch_Code"] = bank_clean["Branch_Code"].astype(str).str.strip().str.zfill(3)
    bank_clean["SWIFT_Code"] = bank_clean["SWIFT_Code"].astype(str).str.strip()

    bank_subset = bank_clean[["Bank_Code", "Branch_Code", "SWIFT_Code"]].drop_duplicates()

    merged_data = merchant_clean.merge(bank_subset, on=["Bank_Code", "Branch_Code"], how="left")
    merged_data["SWIFT_Code"] = merged_data["SWIFT_Code"].fillna("UNKNOWN")

    return merged_data