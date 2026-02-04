# Name: Chen Zixuan
# Admin No.: G2500752C

import pandas as pd
from typing import Dict, Tuple
from collections import defaultdict

def process_merchant_transactions(data_frame: pd.DataFrame) -> Dict[Tuple[str, str], float]:
    """
    Calculate total redemption values per merchant and date using dictionary approach.
    
    Args:
        transaction_df: DataFrame containing transaction records
        
    Returns:
        Dictionary mapping (Merchant_ID, Transaction_Date) to total amount
    """
    
    if data_frame is None or len(data_frame) == 0:
        return {}
    
    accumulation_map = defaultdict(float)
    
    for record in data_frame.itertuples(index=False):
        if getattr(record, 'Remarks', '').strip() != 'Final denomination':
            continue
            
        merchant_identifier = str(getattr(record, 'Merchant_ID', '')).strip().upper()
        transaction_day = str(getattr(record, 'Transaction_Date', '')).strip()
        
        try:
            transaction_value = float(getattr(record, 'Amount_Redeemed_Value', 0.0))
        except (ValueError, TypeError):
            transaction_value = 0.0
        
        composite_key = (merchant_identifier, transaction_day)
        accumulation_map[composite_key] += transaction_value
    
    return dict(accumulation_map)