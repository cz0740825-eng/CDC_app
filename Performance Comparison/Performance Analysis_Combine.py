# Name: Chen Zixuan
# Admin No.: G2500752C

import os
import sys

# Add project root directory to Python path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import loadData
from Algorithms.algorithms_pandas_combine import enhance_merchant_records
from Algorithms.algorithms_dict_combine import create_bank_identifier_mapping, enhance_records_with_identifiers

BANK_PATH = os.path.join("Data", "Fix", "BankCode.csv")
MERCHANT_PATH = os.path.join("Data", "Simulated", "Merchant_Data.csv")

bank_df = loadData.load_financial_codes(BANK_PATH)
merchant_df = loadData.load_vendor_information(MERCHANT_PATH)

# Pandas join
m_pandas = enhance_merchant_records(merchant_df, bank_df)
print("[Pandas Join] UNKNOWN count:", (m_pandas["SWIFT_Code"] == "UNKNOWN").sum())
print(m_pandas[["Merchant_ID","Bank_Code","Branch_Code","SWIFT_Code"]].head(10))

# Dict join
swift_lookup = create_bank_identifier_mapping(bank_df)
m_dict = enhance_records_with_identifiers(merchant_df, swift_lookup)
unknown_cnt = sum(1 for r in m_dict if r.get("SWIFT_Code") == "UNKNOWN")
print("[Dict Join] UNKNOWN count:", unknown_cnt)
print(m_dict[:5])
