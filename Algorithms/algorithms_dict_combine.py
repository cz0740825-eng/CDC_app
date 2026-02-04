# Name: Chen Zixuan
# Admin No.: G2500752C

import pandas as pd
from typing import Dict, Tuple, List, Any

def create_bank_identifier_mapping(bank_data: pd.DataFrame) -> Dict[Tuple[str, str], str]:
    if bank_data is None or bank_data.empty:
        return {}

    identifier_map = {}
    records = bank_data.to_dict(orient='records')
    
    for record in records:
        institution_code = str(record.get('Bank_Code', '')).strip()
        office_code = str(record.get('Branch_Code', '')).strip()
        
        if office_code.isdigit():
            office_code = office_code.zfill(3)
            
        swift_identifier = str(record.get('SWIFT_Code', '')).strip()
        identifier_map[(institution_code, office_code)] = swift_identifier
        
    return identifier_map

def enhance_records_with_identifiers(
    record_data: pd.DataFrame, 
    identifier_mapping: Dict[Tuple[str, str], str]
) -> List[Dict[str, Any]]:
    if record_data is None or record_data.empty:
        return []

    enhanced_records = []
    records = record_data.to_dict(orient='records')
    
    for record in records:
        institution_code = str(record.get('Bank_Code', '')).strip()
        office_code = str(record.get('Branch_Code', '')).strip()
        
        standardized_office_code = office_code.zfill(3) if office_code.isdigit() else office_code
        
        swift_identifier = identifier_mapping.get(
            (institution_code, standardized_office_code), 
            identifier_mapping.get((institution_code, office_code), '')
        )
        
        record['SWIFT_Code'] = swift_identifier if swift_identifier else 'UNKNOWN'
        enhanced_records.append(record)
        
    return enhanced_records