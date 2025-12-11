"""
Value normalizer for PharmaScan pipeline.
Normalizes all extracted values to consistent formats.
"""
import re
from typing import Dict, Any, Optional, Tuple
from rapidfuzz import fuzz, process
from .utils import (
    US_STATES, DRUG_DICTIONARY, PAYMENT_TYPES, clean_text
)
from .validators import validate_field, FieldValidator


class ValueNormalizer:
    
    def __init__(self):
        self.drug_list = DRUG_DICTIONARY
        self.state_codes = list(US_STATES.keys())
        self.payment_types = PAYMENT_TYPES
        self.validator = FieldValidator()
    
    def normalize_name(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value)
        value = re.sub(r'[^a-zA-Z\s.\'-]', '', value)
        
        parts = value.split()
        normalized_parts = []
        
        for part in parts:
            if part.upper() in ['I', 'II', 'III', 'IV', 'V', 'JR', 'SR']:
                normalized_parts.append(part.upper())
            elif len(part) <= 2 and part.upper() == part:
                normalized_parts.append(part.upper())
            else:
                normalized_parts.append(part.capitalize())
        
        result = ' '.join(normalized_parts)
        confidence = 1.0 if result else 0.0
        return result, confidence
    
    def normalize_email(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value).lower()
        value = re.sub(r'\s+', '', value)
        
        value = value.replace(' at ', '@').replace('[at]', '@')
        value = value.replace(' dot ', '.').replace('[dot]', '.')
        
        value = value.replace(',', '.')
        
        pattern = r'[\w.-]+@[\w.-]+\.\w+'
        match = re.search(pattern, value)
        if match:
            return match.group(), 1.0
        
        return value, 0.5
    
    def normalize_phone(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        digits = re.sub(r'\D', '', value)
        
        if len(digits) == 10:
            return digits, 1.0
        elif len(digits) == 11 and digits[0] == '1':
            return digits[1:], 1.0
        elif len(digits) >= 7:
            return digits, 0.7
        
        return value, 0.3
    
    def normalize_date(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value)
        
        day_match = re.match(
            r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*',
            value, re.IGNORECASE
        )
        if day_match:
            value = value[day_match.end():]
        
        patterns = [
            (r'^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$', 'mdy4'),
            (r'^(\d{1,2})[/-](\d{1,2})[/-](\d{2})$', 'mdy2'),
            (r'^(\d{4})[/-](\d{1,2})[/-](\d{1,2})$', 'ymd'),
        ]
        
        for pattern, fmt_type in patterns:
            match = re.match(pattern, value)
            if match:
                groups = match.groups()
                try:
                    if fmt_type == 'ymd':
                        year, month, day = groups
                    else:
                        month, day, year = groups
                    
                    month = int(month)
                    day = int(day)
                    
                    if fmt_type == 'mdy2':
                        year_int = int(year)
                        if year_int > 50:
                            year = f"19{year}"
                        else:
                            year = f"20{year}"
                    
                    if 1 <= month <= 12 and 1 <= day <= 31:
                        return f"{month:02d}/{day:02d}/{year}", 1.0
                except:
                    pass
        
        return value, 0.3
    
    def normalize_state(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value).upper()
        
        if value in US_STATES:
            return value, 1.0
        
        for code, name in US_STATES.items():
            if name.upper() == value:
                return code, 1.0
        
        result = process.extractOne(value, self.state_codes, scorer=fuzz.ratio)
        if result and result[1] >= 80:
            return result[0], result[1] / 100.0
        
        if len(value) == 2 and value.isalpha():
            return value, 0.5
        
        return value, 0.3
    
    def normalize_zip(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        digits = re.sub(r'\D', '', value)
        
        if len(digits) == 5:
            return digits, 1.0
        elif len(digits) == 9:
            return f"{digits[:5]}", 1.0
        elif len(digits) > 5:
            return digits[:5], 0.8
        
        return value, 0.3
    
    def normalize_amount(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value)
        cleaned = re.sub(r'[^\d.]', '', value)
        
        if not cleaned:
            return value, 0.0
        
        if '.' in cleaned:
            parts = cleaned.split('.')
            if len(parts) >= 2:
                integer_part = parts[0] or '0'
                decimal_part = parts[-1][:2].ljust(2, '0')
                return f"${integer_part}.{decimal_part}", 1.0
        else:
            return f"${cleaned}.00", 0.9
        
        return value, 0.3
    
    def normalize_drug(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value).upper()
        
        if value in self.drug_list:
            return value, 1.0
        
        result = process.extractOne(value, self.drug_list, scorer=fuzz.ratio)
        if result and result[1] >= 75:
            return result[0], result[1] / 100.0
        
        return value, 0.5
    
    def normalize_dosage(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value).upper()
        
        pattern = r'(\d+\.?\d*)\s*(MG|MCG|G|ML)?'
        match = re.search(pattern, value, re.IGNORECASE)
        
        if match:
            number = match.group(1)
            unit = match.group(2) or 'MG'
            return f"{number} {unit.upper()}", 1.0
        
        return value, 0.5
    
    def normalize_gender(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value).upper()
        
        if value in ['MALE', 'M']:
            return 'MALE', 1.0
        elif value in ['FEMALE', 'F']:
            return 'FEMALE', 1.0
        elif value in ['OTHER', 'O']:
            return 'OTHER', 0.9
        
        return value, 0.3
    
    def normalize_yes_no(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value).upper()
        
        yes_values = ['YES', 'Y', 'TRUE', '1']
        no_values = ['NO', 'N', 'FALSE', '0', 'NA', 'N/A', 'N.A', 'NOI', 'NOE']
        
        if value in yes_values:
            return 'YES', 1.0
        elif value in no_values:
            return 'NO', 1.0
        
        return value, 0.3
    
    def normalize_payment_type(self, value: str) -> Tuple[str, float]:
        if not value:
            return '', 0.0
        
        value = clean_text(value).upper()
        
        for ptype in self.payment_types:
            if value == ptype or ptype in value:
                return ptype, 1.0
        
        result = process.extractOne(value, self.payment_types, scorer=fuzz.ratio)
        if result and result[1] >= 70:
            return result[0], result[1] / 100.0
        
        return value, 0.5
    
    def normalize_field(self, field_name: str, value: str) -> Tuple[str, float]:
        if not value or not value.strip():
            return '', 0.0
        
        normalizers = {
            'UserID': lambda v: (re.sub(r'\D', '', v)[:5], 1.0 if len(re.sub(r'\D', '', v)) >= 5 else 0.5),
            'CustomerName': self.normalize_name,
            'BillingName': self.normalize_name,
            'ShipperName': self.normalize_name,
            'Name_P_Holder': self.normalize_name,
            'STM_Name': self.normalize_name,
            'EmailAddress': self.normalize_email,
            'PhNo_1': self.normalize_phone,
            'PhNo_2': self.normalize_phone,
            'D_Birth': self.normalize_date,
            'DOB': self.normalize_date,
            'CreateDate': self.normalize_date,
            'UpdateDate': self.normalize_date,
            'State_1': self.normalize_state,
            'State_2': self.normalize_state,
            'Zip_1': self.normalize_zip,
            'Zip_2': self.normalize_zip,
            'Sex_1': self.normalize_gender,
            'Sex_2': self.normalize_gender,
            'Alcoholic': self.normalize_yes_no,
            'Smoker': self.normalize_yes_no,
            'PastSug': self.normalize_yes_no,
            'Diabetic': self.normalize_yes_no,
            'Allergiesd': self.normalize_yes_no,
            'TotalAmount': self.normalize_amount,
            'ShippingCost': self.normalize_amount,
            'Cost': self.normalize_amount,
            'PillRate': self.normalize_amount,
            'Medicine': self.normalize_drug,
            'Dosage': self.normalize_dosage,
            'CardName': self.normalize_payment_type,
        }
        
        if field_name in normalizers:
            return normalizers[field_name](value)
        
        return clean_text(value), 0.8
