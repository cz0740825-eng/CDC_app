# Name: Chen Zixuan
# Admin No.: G2500752C

import pandas as pd
import re
import os
from typing import Optional, List, Dict, Tuple, Union, Any

pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.max_colwidth', None)
pd.set_option('display.expand_frame_repr', False)

MONEY_REGEX = re.compile(r'[^0-9.-]+')

def process_money_string(value) -> float:
    if pd.isnull(value):
        return 0.0
    clean_string = str(value).strip()
    numeric_only = MONEY_REGEX.sub('', clean_string)
    if not numeric_only:
        return 0.0
    try:
        return float(numeric_only)
    except ValueError:
        return 0.0

def parse_date_string(date_str: str) -> str:
    if not date_str or pd.isna(date_str):
        return ""
    cleaned = str(date_str).strip()
    if len(cleaned) >= 10:
        return cleaned[:10]
    return ""

def sanitize_field(content) -> str:
    if content is None or pd.isnull(content):
        return ""
    return str(content).strip()

def import_cdc_transactions(data_file: str) -> Optional[pd.DataFrame]:
    try:
        data_frame = pd.read_csv(data_file)
        data_frame.columns = [col.strip() for col in data_frame.columns]
        for column in data_frame.columns:
            data_frame[column] = data_frame[column].apply(sanitize_field)
        if "Merchant_ID" in data_frame.columns:
            data_frame["Merchant_ID"] = data_frame["Merchant_ID"].str.upper()
        if "Transaction_ID" in data_frame.columns:
            data_frame["Transaction_ID"] = data_frame["Transaction_ID"]
        if "Household_ID" in data_frame.columns:
            data_frame["Household_ID"] = data_frame["Household_ID"]
        if "Voucher_Code" in data_frame.columns:
            data_frame["Voucher_Code"] = data_frame["Voucher_Code"]
        if "Denomination_Used" in data_frame.columns:
            data_frame["Denomination_Value"] = data_frame["Denomination_Used"].apply(process_money_string)
        if "Amount_Redeemed" in data_frame.columns:
            data_frame["Amount_Redeemed_Value"] = data_frame["Amount_Redeemed"].apply(process_money_string)
        if "Transaction_Date_Time" in data_frame.columns:
            data_frame["Transaction_Date"] = data_frame["Transaction_Date_Time"].apply(parse_date_string)
        else:
            data_frame["Transaction_Date"] = ""
        return data_frame.reset_index(drop=True)
    except FileNotFoundError as fnf_error:
        print(f"Could not locate file: {data_file}")
        return None
    except Exception as general_error:
        print(f"Error processing {data_file}: {general_error}")
        return None

def convert_dataframe_to_list(data_frame: pd.DataFrame) -> List[List]:
    if data_frame is None or data_frame.empty:
        return []
    return data_frame.values.tolist()

def convert_dataframe_to_dict_structure(data_frame: pd.DataFrame, format_type: str = 'records') -> Union[Dict[Any, Any], List[Dict[Any, Any]]]:
    if data_frame is None or data_frame.empty:
        if format_type == 'records':
            return []
        return {}
    return data_frame.to_dict(orient=format_type)

def load_financial_codes(csv_path: str) -> Optional[pd.DataFrame]:
    try:
        code_data = pd.read_csv(csv_path)
        code_data.columns = [col.strip() for col in code_data.columns]
        for col in code_data.columns:
            code_data[col] = code_data[col].apply(sanitize_field)
        if "Bank_Code" in code_data.columns:
            code_data["Bank_Code"] = code_data["Bank_Code"].astype(str)
        if "Branch_Code" in code_data.columns:
            code_data["Branch_Code"] = code_data["Branch_Code"].astype(str).str.strip().str.zfill(3)
        if "SWIFT_Code" in code_data.columns:
            code_data["SWIFT_Code"] = code_data["SWIFT_Code"].astype(str)
        if "Bank_Code" in code_data.columns:
            code_data = code_data[code_data["Bank_Code"] != ""]
        return code_data.reset_index(drop=True)
    except FileNotFoundError:
        print(f"Missing file: {csv_path}")
        return None
    except Exception as error:
        print(f"Error loading banking data: {error}")
        return None

def load_vendor_information(file_location: str) -> Optional[pd.DataFrame]:
    try:
        vendor_data = pd.read_csv(file_location)
        vendor_data.columns = [col.strip() for col in vendor_data.columns]
        for col in vendor_data.columns:
            vendor_data[col] = vendor_data[col].apply(sanitize_field)
        if "Merchant_ID" in vendor_data.columns:
            vendor_data["Merchant_ID"] = vendor_data["Merchant_ID"].str.upper()
        return vendor_data.reset_index(drop=True)
    except FileNotFoundError:
        print(f"Could not find vendor file: {file_location}")
        return None
    except Exception as error:
        print(f"Problem with vendor data: {error}")
        return None

def create_vendor_reference(vendor_dataframe: pd.DataFrame) -> Dict[str, Dict]:
    if vendor_dataframe is None or vendor_dataframe.empty:
        return {}
    vendor_dict = {}
    for vendor_record in vendor_dataframe.to_dict(orient="records"):
        vendor_identifier = vendor_record.get("Merchant_ID", "")
        if vendor_identifier:
            vendor_dict[vendor_identifier] = vendor_record
    return vendor_dict

def create_swift_code_mapping(bank_dataframe: pd.DataFrame) -> Dict[Tuple[str, str], str]:
    if bank_dataframe is None or bank_dataframe.empty:
        return {}
    swift_mapping = {}
    for record in bank_dataframe.to_dict(orient="records"):
        bank = record.get("Bank_Code", "")
        branch = record.get("Branch_Code", "")
        swift = record.get("SWIFT_Code", "")
        if bank and branch:
            swift_mapping[(bank, branch)] = swift
    return swift_mapping

def build_transaction_summary_index(transaction_data: pd.DataFrame) -> Dict[Tuple[str, str], float]:
    if transaction_data is None or transaction_data.empty:
        return {}
    summary = {}
    for record in transaction_data.to_dict(orient="records"):
        vendor = str(record.get("Merchant_ID", "")).strip().upper()
        trans_date = str(record.get("Transaction_Date", "")).strip()
        comment = str(record.get("Remarks", "")).strip()
        if comment == "Final denomination":
            amount = float(record.get("Amount_Redeemed_Value", 0.0))
            key = (vendor, trans_date)
            current_total = summary.get(key, 0.0)
            summary[key] = current_total + amount
    return summary

def save_to_excel(bank_data, vendor_data, transaction_data, summary_index, output_path):
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
            sheets_created = False
            if bank_data is not None and not bank_data.empty:
                bank_data.head(2).to_excel(writer, sheet_name='BankCodes', index=False)
                sheets_created = True
            if vendor_data is not None and not vendor_data.empty:
                vendor_data.head(2).to_excel(writer, sheet_name='Vendors', index=False)
                sheets_created = True
            if transaction_data is not None and not transaction_data.empty:
                transaction_data.head(2).to_excel(writer, sheet_name='Transactions', index=False)
                sheets_created = True
            if summary_index:
                summary_df = pd.DataFrame([(k[0], k[1], v) for k, v in list(summary_index.items())[:5]], 
                                        columns=['Merchant_ID', 'Transaction_Date', 'Total_Amount'])
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                sheets_created = True
            if not sheets_created:
                empty_df = pd.DataFrame({'Message': ['No data available to display']})
                empty_df.to_excel(writer, sheet_name='NoData', index=False)
        print(f"Excel file saved: {output_path}")
        return True
    except Exception as e:
        print(f"Excel save error: {str(e)}")
        return False

def display_data_preview():
    bank_info = load_financial_codes("Data/Fix/BankCode.csv")
    vendor_info = load_vendor_information("Data/Simulated/Merchant_Data.csv")
    transaction_info = import_cdc_transactions("Data/Simulated/Redemptions_Data/Redeem2025120200.csv")
    
    summary_index = {}
    if transaction_info is not None:
        summary_index = build_transaction_summary_index(transaction_info)
    
    output_dir = r"C:\Users\cz074\Desktop\Chen Zixuan_Individual_Assignment"
    output_file = os.path.join(output_dir, "Output_Preview.xlsx")
    save_success = save_to_excel(bank_info, vendor_info, transaction_info, summary_index, output_file)
    
    if bank_info is not None:
        print("Bank Code Data Preview:")
        print(bank_info.head(2))
        print()
    if vendor_info is not None:
        print("Vendor Data Preview:")
        print(vendor_info.head(2))
        print()
    if transaction_info is not None:
        print("Transaction Data Preview:")
        print(transaction_info.head(2))
        print()
        print("Transaction Summary (first 5 entries):")
        for index_key, total_amount in list(summary_index.items())[:5]:
            print(f"{index_key}: {total_amount}")
    if save_success:
        print(f"\nData exported to: {output_file}")

if __name__ == "__main__":
    display_data_preview()