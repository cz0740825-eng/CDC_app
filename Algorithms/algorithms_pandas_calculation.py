# Name: Chen Zixuan
# Admin No.: G2500752C

import pandas as pd
from typing import Dict, Tuple

def compute_daily_merchant_totals(transaction_data: pd.DataFrame) -> Dict[Tuple[str, str], float]:
    """
    Calculate total redemption amounts for each merchant on daily basis.
    
    Args:
        transaction_data: DataFrame containing transaction records
        
    Returns:
        Dictionary with merchant-date tuples as keys and total amounts as values
    """
    # Validate input data existence and content
    if transaction_data is None or transaction_data.empty:
        return {}
    
    mask = transaction_data["Remarks"] == "Final denomination"
    if mask.sum() == 0:
        return {}
    
    relevant_transactions = transaction_data[mask]
    
    try:
        result_dict = relevant_transactions.groupby(
            ["Merchant_ID", "Transaction_Date"]
        )["Amount_Redeemed_Value"].sum().to_dict()
        
        return result_dict
    except Exception as e:
        print(f"Aggregation error: {e}")
        return {}