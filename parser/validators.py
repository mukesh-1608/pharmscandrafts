"""
Data validators for PharmaScan pipeline.
Validates each field type according to expected patterns.
"""
import re
from typing import Tuple, Optional
from .utils import (
    US_STATES, DRUG_DICTIONARY, PAYMENT_TYPES, YES_NO_KEYWORDS,
    GENDER_KEYWORDS, BLOOD_GROUPS, is_valid_email, is_valid_phone,
    is_valid_zip, is_valid_date, is_valid_amount, is_valid_user_id
)


class FieldValidator:
    
    @staticmethod
    def validate_user_id(value: str) -> Tuple[bool, str, float]:
        cleaned = re.sub(r'\D', '', value)
        if len(cleaned) == 5:
            return True, cleaned, 1.0
        if len(cleaned) > 5:
            return True, cleaned[:5], 0.8
        return False, value, 0.0
    
    @staticmethod
    def validate_email(value: str) -> Tuple[bool, str, float]:
        value = value.strip().lower()
        value = re.sub(r'\s+', '', value)
        value = value.replace(' at ', '@').replace('[at]', '@')
        value = value.replace(' dot ', '.').replace('[dot]', '.')
        
        if is_valid_email(value):
            return True, value, 1.0
        
        pattern = r'[\w.-]+@[\w.-]+\.\w+'
        match = re.search(pattern, value, re.IGNORECASE)
        if match:
            return True, match.group(), 0.9
        
        return False, value, 0.0
    
    @staticmethod
    def validate_name(value: str) -> Tuple[bool, str, float]:
        value = re.sub(r'[^a-zA-Z\s.\'-]', '', value)
        value = re.sub(r'\s+', ' ', value).strip()
        value = ' '.join(word.capitalize() for word in value.split())
        
        if len(value) >= 2 and re.match(r'^[A-Za-z]', value):
            return True, value, 1.0
        return False, value, 0.5
    
    @staticmethod
    def validate_phone(value: str) -> Tuple[bool, str, float]:
        digits = re.sub(r'\D', '', value)
        
        if len(digits) == 10:
            formatted = f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
            return True, formatted, 1.0
        elif len(digits) == 11 and digits[0] == '1':
            formatted = f"{digits[1:4]}-{digits[4:7]}-{digits[7:]}"
            return True, formatted, 1.0
        elif len(digits) >= 7:
            return True, digits, 0.7
        
        return False, value, 0.0
    
    @staticmethod
    def validate_date(value: str) -> Tuple[bool, str, float]:
        value = value.strip()
        
        day_prefix = re.match(
            r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*',
            value, re.IGNORECASE
        )
        if day_prefix:
            value = value[day_prefix.end():]
        
        patterns = [
            (r'^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$', '{:02d}/{:02d}/{}'),
            (r'^(\d{1,2})[/-](\d{1,2})[/-](\d{2})$', '{:02d}/{:02d}/19{}'),
            (r'^(\d{4})[/-](\d{1,2})[/-](\d{1,2})$', '{:02d}/{:02d}/{}'),
        ]
        
        for pattern, fmt in patterns:
            match = re.match(pattern, value)
            if match:
                groups = match.groups()
                try:
                    if pattern.startswith(r'^(\d{4})'):
                        year, month, day = groups
                        formatted = fmt.format(int(day), int(month), year)
                    else:
                        month, day, year = groups
                        if len(year) == 2:
                            year_int = int(year)
                            if year_int > 50:
                                year = f"19{year}"
                            else:
                                year = f"20{year}"
                        formatted = f"{int(month):02d}/{int(day):02d}/{year}"
                    return True, formatted, 1.0
                except:
                    pass
        
        return False, value, 0.0
    
    @staticmethod
    def validate_state(value: str) -> Tuple[bool, str, float]:
        value = value.strip().upper()
        
        if value in US_STATES:
            return True, value, 1.0
        
        for code, name in US_STATES.items():
            if name.upper() == value:
                return True, code, 1.0
        
        if len(value) == 2 and value.isalpha():
            return True, value, 0.5
        
        return False, value, 0.0
    
    @staticmethod
    def validate_zip(value: str) -> Tuple[bool, str, float]:
        digits = re.sub(r'\D', '', value)
        
        if len(digits) == 5:
            return True, digits, 1.0
        elif len(digits) == 9:
            return True, f"{digits[:5]}-{digits[5:]}", 1.0
        elif len(digits) > 5:
            return True, digits[:5], 0.8
        
        return False, value, 0.0
    
    @staticmethod
    def validate_gender(value: str) -> Tuple[bool, str, float]:
        value = value.strip().upper()
        
        if value in ['MALE', 'M']:
            return True, 'MALE', 1.0
        elif value in ['FEMALE', 'F']:
            return True, 'FEMALE', 1.0
        elif value in ['OTHER', 'O']:
            return True, 'OTHER', 0.9
        
        return False, value, 0.0
    
    @staticmethod
    def validate_yes_no(value: str) -> Tuple[bool, str, float]:
        value = value.strip().upper()
        
        yes_values = ['YES', 'Y', 'TRUE', '1']
        no_values = ['NO', 'N', 'FALSE', '0', 'NA', 'N/A', 'N.A', 'NOI', 'NOE']
        
        if value in yes_values:
            return True, 'YES', 1.0
        elif value in no_values:
            return True, 'NO', 1.0
        
        return False, value, 0.0
    
    @staticmethod
    def validate_amount(value: str) -> Tuple[bool, str, float]:
        value = value.strip()
        has_dollar = '$' in value
        
        digits_and_dots = re.sub(r'[^\d.]', '', value)
        
        if '.' in digits_and_dots:
            parts = digits_and_dots.split('.')
            if len(parts) == 2:
                integer_part = parts[0] or '0'
                decimal_part = parts[1][:2].ljust(2, '0')
                formatted = f"${integer_part}.{decimal_part}"
                return True, formatted, 1.0
        elif digits_and_dots:
            formatted = f"${digits_and_dots}.00"
            return True, formatted, 0.9
        
        return False, value, 0.0
    
    @staticmethod
    def validate_drug(value: str) -> Tuple[bool, str, float]:
        value = value.strip().upper()
        
        if value in DRUG_DICTIONARY:
            return True, value, 1.0
        
        return False, value, 0.5
    
    @staticmethod
    def validate_dosage(value: str) -> Tuple[bool, str, float]:
        value = value.strip().upper()
        
        pattern = r'^(\d+\.?\d*)\s*(MG|MCG|G|ML|TABLETS?|PILLS?|CAPS?)?$'
        match = re.match(pattern, value, re.IGNORECASE)
        
        if match:
            number = match.group(1)
            unit = match.group(2) or 'MG'
            unit = unit.upper()
            if unit.startswith('TABLET'):
                unit = 'TABLETS'
            elif unit.startswith('PILL'):
                unit = 'PILLS'
            elif unit.startswith('CAP'):
                unit = 'CAPS'
            formatted = f"{number} {unit}"
            return True, formatted, 1.0
        
        numbers = re.findall(r'\d+\.?\d*', value)
        if numbers:
            return True, f"{numbers[0]} MG", 0.7
        
        return False, value, 0.0
    
    @staticmethod
    def validate_blood_group(value: str) -> Tuple[bool, str, float]:
        value = value.strip().upper()
        
        value = value.replace(' ', '')
        
        if value in BLOOD_GROUPS:
            return True, value, 1.0
        
        match = re.match(r'^(A|B|AB|O)([+-])$', value)
        if match:
            return True, f"{match.group(1)}{match.group(2)}", 1.0
        
        return False, value, 0.0
    
    @staticmethod
    def validate_payment_type(value: str) -> Tuple[bool, str, float]:
        value = value.strip().upper()
        
        for ptype in PAYMENT_TYPES:
            if value == ptype or value in ptype:
                return True, ptype, 1.0
        
        return False, value, 0.5


def validate_field(field_name: str, value: str) -> Tuple[bool, str, float]:
    if not value or not value.strip():
        return False, '', 0.0
    
    validator = FieldValidator()
    
    field_validators = {
        'UserID': validator.validate_user_id,
        'EmailAddress': validator.validate_email,
        'CustomerName': validator.validate_name,
        'BillingName': validator.validate_name,
        'ShipperName': validator.validate_name,
        'Name_P_Holder': validator.validate_name,
        'STM_Name': validator.validate_name,
        'PhNo_1': validator.validate_phone,
        'PhNo_2': validator.validate_phone,
        'D_Birth': validator.validate_date,
        'DOB': validator.validate_date,
        'CreateDate': validator.validate_date,
        'UpdateDate': validator.validate_date,
        'State_1': validator.validate_state,
        'State_2': validator.validate_state,
        'Zip_1': validator.validate_zip,
        'Zip_2': validator.validate_zip,
        'Sex_1': validator.validate_gender,
        'Sex_2': validator.validate_gender,
        'Alcoholic': validator.validate_yes_no,
        'Smoker': validator.validate_yes_no,
        'PastSug': validator.validate_yes_no,
        'Diabetic': validator.validate_yes_no,
        'Allergiesd': validator.validate_yes_no,
        'TotalAmount': validator.validate_amount,
        'ShippingCost': validator.validate_amount,
        'Cost': validator.validate_amount,
        'PillRate': validator.validate_amount,
        'Medicine': validator.validate_drug,
        'Dosage': validator.validate_dosage,
        'Blood_Group': validator.validate_blood_group,
        'CardName': validator.validate_payment_type,
    }
    
    if field_name in field_validators:
        return field_validators[field_name](value)
    
    return True, value.strip(), 0.8
