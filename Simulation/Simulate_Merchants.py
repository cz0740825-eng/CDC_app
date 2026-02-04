# Name: Chen Zixuan
# Admin No.: G2500752C

import argparse
import os
import random
import string
from datetime import datetime, timedelta
import pandas as pd

DEFAULT_BANK_PATH = os.path.join("Data", "Fix", "BankCode.csv")
DEFAULT_OUT_PATH = os.path.join("Data", "Simulated", "Merchant_Data.csv")

MERCHANT_NAME_PREFIXES = [
    "Global", "Prime", "Elite", "Royal", "Pacific", "Metro", "Capital", "Heritage",
    "Liberty", "Prestige", "Summit", "Infinity", "Apex", "Vanguard", "Horizon"
]
MERCHANT_NAME_TYPES = [
    "Supermarket", "Convenience Store", "Department Store", "Restaurant", "Electronics",
    "Pharmacy", "Bookstore", "Hardware Store", "Clothing Boutique", "Jewelry",
    "Sports Goods", "Furniture", "Automotive", "Pet Shop", "Garden Center"
]
COMPANY_SUFFIXES = ["Inc", "Corporation", "Group", "Company", "Holdings", "International", "Ventures", "Partners"]

def ensure_dir_for_file(filepath):
    folder = os.path.dirname(filepath)
    if folder:
        os.makedirs(folder, exist_ok=True)

def random_uen():
    digits = "".join(random.choices(string.digits, k=9))
    letter = random.choice(string.ascii_uppercase)
    return f"{digits}{letter}"

def random_account_number():
    if random.random() < 0.6:
        a = "".join(random.choices(string.digits, k=3))
        b = "".join(random.choices(string.digits, k=3))
        c = "".join(random.choices(string.digits, k=3))
        return f"{a}-{b}-{c}"
    else:
        return "".join(random.choices(string.digits, k=10))

def random_company_name(base):
    suffix = random.choice(COMPANY_SUFFIXES)
    if suffix in ["Inc", "Corporation"]:
        return f"{base} {suffix}"
    return f"{base} {suffix}"

def random_registration_date(start_date, end_date):
    s = datetime.strptime(start_date, "%Y-%m-%d")
    e = datetime.strptime(end_date, "%Y-%m-%d")
    if e < s:
        s, e = e, s
    delta_days = (e - s).days
    d = s + timedelta(days=random.randint(0, max(delta_days, 0)))
    return d.strftime("%Y-%m-%d")

def pick_status():
    r = random.random()
    if r < 0.85:
        return "Active"
    if r < 0.95:
        return "Pending"
    return "Suspended"

def load_bankcode(bank_path):
    df = pd.read_csv(bank_path)
    df.columns = [c.strip() for c in df.columns]
    required = ["Bank_Code", "Bank_Name", "Branch_Code", "Branch_Name", "SWIFT_Code"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"BankCode.csv missing required columns: {missing}")
    for col in ["Bank_Code", "Bank_Name", "Branch_Code", "Branch_Name", "SWIFT_Code"]:
        df[col] = df[col].astype(str).str.strip()
    df = df[(df["Bank_Code"] != "") & (df["Branch_Code"] != "") & (df["SWIFT_Code"] != "")]
    if df.empty:
        raise ValueError("BankCode.csv has no usable rows after cleaning.")
    return df

def generate_merchants(bank_df, n_merchants, reg_start, reg_end):
    rows = []
    used_names = set()
    for i in range(1, n_merchants + 1):
        merchant_id = f"M{i:03d}"
        while True:
            base = f"{random.choice(MERCHANT_NAME_PREFIXES)} {random.choice(MERCHANT_NAME_TYPES)}"
            if base not in used_names:
                used_names.add(base)
                break
        merchant_name = base
        uen = random_uen()
        bank_row = bank_df.sample(1, random_state=None).iloc[0]
        bank_name = bank_row["Bank_Name"]
        bank_code = bank_row["Bank_Code"]
        branch_code = bank_row["Branch_Code"]
        account_number = random_account_number()
        account_holder_name = random_company_name(merchant_name)
        registration_date = random_registration_date(reg_start, reg_end)
        status = pick_status()
        rows.append({
            "Merchant_ID": merchant_id,
            "Merchant_Name": merchant_name,
            "UEN": uen,
            "Bank_Name": bank_name,
            "Bank_Code": bank_code,
            "Branch_Code": branch_code,
            "Account_Number": account_number,
            "Account_Holder_Name": account_holder_name,
            "Registration_Date": registration_date,
            "Status": status
        })
    return pd.DataFrame(rows)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bank_path", default=DEFAULT_BANK_PATH)
    parser.add_argument("--out_path", default=DEFAULT_OUT_PATH)
    parser.add_argument("--n_merchants", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--reg_start", default="2025-10-01")
    parser.add_argument("--reg_end", default="2025-10-31")
    args = parser.parse_args()
    random.seed(args.seed)
    bank_df = load_bankcode(args.bank_path)
    merchants_df = generate_merchants(bank_df, args.n_merchants, args.reg_start, args.reg_end)
    ensure_dir_for_file(args.out_path)
    merchants_df.to_csv(args.out_path, index=False)
    print(f"[OK] Generated: {args.out_path}")
    print(f"[Info] Rows: {len(merchants_df)}")
    print("[Preview]")
    print(merchants_df.head(5).to_string(index=False))

if __name__ == "__main__":
    main()