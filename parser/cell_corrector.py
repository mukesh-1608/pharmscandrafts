"""
Cell corrector for PharmaScan pipeline.
Implements fuzzy matching and context-aware error correction.
"""
import re
from typing import Dict, Any, List, Tuple, Optional
from rapidfuzz import fuzz, process
from .utils import (
    US_STATES, DRUG_DICTIONARY, PAYMENT_TYPES, YES_NO_KEYWORDS,
    GENDER_KEYWORDS, clean_text
)
from .value_normalizer import ValueNormalizer


class FuzzyMatcher:
    
    def __init__(self, threshold: float = 75.0):
        self.threshold = threshold
        self.normalizer = ValueNormalizer()
    
    def match_drug(self, text: str) -> Tuple[Optional[str], float]:
        if not text:
            return None, 0.0
        
        text = text.strip().upper()
        
        if text in DRUG_DICTIONARY:
            return text, 100.0
        
        result = process.extractOne(text, DRUG_DICTIONARY, scorer=fuzz.ratio)
        if result and result[1] >= self.threshold:
            return result[0], result[1]
        
        result = process.extractOne(text, DRUG_DICTIONARY, scorer=fuzz.partial_ratio)
        if result and result[1] >= self.threshold + 10:
            return result[0], result[1] * 0.9
        
        return None, 0.0
    
    def match_state(self, text: str) -> Tuple[Optional[str], float]:
        if not text:
            return None, 0.0
        
        text = text.strip().upper()
        
        if text in US_STATES:
            return text, 100.0
        
        for code, name in US_STATES.items():
            if name.upper() == text:
                return code, 100.0
        
        state_codes = list(US_STATES.keys())
        result = process.extractOne(text, state_codes, scorer=fuzz.ratio)
        if result and result[1] >= 80:
            return result[0], result[1]
        
        return None, 0.0
    
    def match_payment_type(self, text: str) -> Tuple[Optional[str], float]:
        if not text:
            return None, 0.0
        
        text = text.strip().upper()
        
        for ptype in PAYMENT_TYPES:
            if text == ptype or ptype in text:
                return ptype, 100.0
        
        result = process.extractOne(text, PAYMENT_TYPES, scorer=fuzz.ratio)
        if result and result[1] >= self.threshold:
            return result[0], result[1]
        
        return None, 0.0
    
    def match_yes_no(self, text: str) -> Tuple[Optional[str], float]:
        if not text:
            return None, 0.0
        
        text = text.strip().upper()
        
        yes_values = ['YES', 'Y', 'TRUE', '1']
        no_values = ['NO', 'N', 'FALSE', '0', 'NA', 'N/A', 'N.A', 'NOI', 'NOE']
        
        if text in yes_values:
            return 'YES', 100.0
        if text in no_values:
            return 'NO', 100.0
        
        for val in yes_values:
            if fuzz.ratio(text, val) >= 80:
                return 'YES', fuzz.ratio(text, val)
        
        for val in no_values:
            if fuzz.ratio(text, val) >= 80:
                return 'NO', fuzz.ratio(text, val)
        
        return None, 0.0
    
    def match_gender(self, text: str) -> Tuple[Optional[str], float]:
        if not text:
            return None, 0.0
        
        text = text.strip().upper()
        
        if text in ['MALE', 'M']:
            return 'MALE', 100.0
        if text in ['FEMALE', 'F']:
            return 'FEMALE', 100.0
        
        if fuzz.ratio(text, 'MALE') >= 80:
            return 'MALE', fuzz.ratio(text, 'MALE')
        if fuzz.ratio(text, 'FEMALE') >= 80:
            return 'FEMALE', fuzz.ratio(text, 'FEMALE')
        
        return None, 0.0


class CellCorrector:
    
    def __init__(self):
        self.fuzzy = FuzzyMatcher()
        self.normalizer = ValueNormalizer()
    
    def correct_cell(self, field_name: str, value: str, 
                     context: Dict[str, Any] = None) -> Tuple[str, float]:
        if not value or not value.strip():
            return '', 0.0
        
        value = clean_text(value)
        
        correctors = {
            'UserID': self._correct_user_id,
            'CustomerName': self._correct_name,
            'BillingName': self._correct_name,
            'ShipperName': self._correct_name,
            'Name_P_Holder': self._correct_name,
            'STM_Name': self._correct_name,
            'EmailAddress': self._correct_email,
            'PhNo_1': self._correct_phone,
            'PhNo_2': self._correct_phone,
            'D_Birth': self._correct_date,
            'DOB': self._correct_date,
            'CreateDate': self._correct_date,
            'UpdateDate': self._correct_date,
            'State_1': self._correct_state,
            'State_2': self._correct_state,
            'Zip_1': self._correct_zip,
            'Zip_2': self._correct_zip,
            'City_1': self._correct_city,
            'City_2': self._correct_city,
            'Sex_1': self._correct_gender,
            'Sex_2': self._correct_gender,
            'Alcoholic': self._correct_yes_no,
            'Smoker': self._correct_yes_no,
            'PastSug': self._correct_yes_no,
            'Diabetic': self._correct_yes_no,
            'Allergiesd': self._correct_yes_no,
            'TotalAmount': self._correct_amount,
            'ShippingCost': self._correct_amount,
            'Cost': self._correct_amount,
            'PillRate': self._correct_amount,
            'Medicine': self._correct_drug,
            'Dosage': self._correct_dosage,
            'Tablets': self._correct_quantity,
            'CardName': self._correct_payment_type,
        }
        
        if field_name in correctors:
            return correctors[field_name](value, context)
        
        return value, 0.8
    
    def _correct_user_id(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        digits = re.sub(r'\D', '', value)
        if len(digits) >= 5:
            return digits[:5], 1.0
        return value, 0.5
    
    def _correct_name(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        value = re.sub(r'[^a-zA-Z\s.\'-]', '', value)
        value = re.sub(r'\s+', ' ', value).strip()
        
        parts = value.split()
        corrected_parts = []
        
        for part in parts:
            if part.upper() in ['JR', 'SR', 'I', 'II', 'III', 'IV', 'V']:
                corrected_parts.append(part.upper())
            elif len(part) <= 2:
                corrected_parts.append(part.upper())
            else:
                corrected_parts.append(part.capitalize())
        
        result = ' '.join(corrected_parts)
        return result, 1.0 if result else 0.0
    
    def _correct_email(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        value = value.lower().strip()
        value = re.sub(r'\s+', '', value)
        
        value = value.replace(',', '.')
        
        pattern = r'[\w.-]+@[\w.-]+\.\w+'
        match = re.search(pattern, value)
        if match:
            return match.group(), 1.0
        
        return value, 0.5
    
    def _correct_phone(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        digits = re.sub(r'\D', '', value)
        
        if len(digits) == 10:
            return digits, 1.0
        elif len(digits) == 11 and digits[0] == '1':
            return digits[1:], 1.0
        elif len(digits) >= 7:
            return digits, 0.7
        
        return value, 0.3
    
    def _correct_date(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        day_match = re.match(
            r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*',
            value, re.IGNORECASE
        )
        if day_match:
            value = value[day_match.end():]
        
        patterns = [
            (r'^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$', 'mdy4'),
            (r'^(\d{1,2})[/-](\d{1,2})[/-](\d{2})$', 'mdy2'),
        ]
        
        for pattern, fmt_type in patterns:
            match = re.match(pattern, value.strip())
            if match:
                month, day, year = match.groups()
                if fmt_type == 'mdy2':
                    year_int = int(year)
                    year = f"19{year}" if year_int > 50 else f"20{year}"
                return f"{int(month):02d}/{int(day):02d}/{year}", 1.0
        
        return value, 0.5
    
    def _correct_state(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        matched, score = self.fuzzy.match_state(value)
        if matched:
            return matched, score / 100.0
        return value.upper()[:2] if len(value) >= 2 else value, 0.5
    
    def _correct_zip(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        digits = re.sub(r'\D', '', value)
        if len(digits) >= 5:
            return digits[:5], 1.0
        return value, 0.5
    
    def _correct_city(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        value = re.sub(r'[^a-zA-Z\s.\'-]', '', value)
        value = ' '.join(word.capitalize() for word in value.split())
        return value, 0.9
    
    def _correct_gender(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        matched, score = self.fuzzy.match_gender(value)
        if matched:
            return matched, score / 100.0
        return value, 0.5
    
    def _correct_yes_no(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        matched, score = self.fuzzy.match_yes_no(value)
        if matched:
            return matched, score / 100.0
        return value, 0.5
    
    def _correct_amount(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        cleaned = re.sub(r'[^\d.]', '', value)
        if not cleaned:
            return value, 0.0
        
        if '.' in cleaned:
            parts = cleaned.split('.')
            integer = parts[0] or '0'
            decimal = parts[-1][:2].ljust(2, '0')
            return f"${integer}.{decimal}", 1.0
        
        return f"${cleaned}.00", 0.9
    
    def _correct_drug(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        matched, score = self.fuzzy.match_drug(value)
        if matched:
            return matched, score / 100.0
        return value.upper(), 0.5
    
    def _correct_dosage(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        match = re.search(r'(\d+\.?\d*)\s*(MG|MCG|G|ML)?', value.upper())
        if match:
            number = match.group(1)
            unit = match.group(2) or 'MG'
            return f"{number} {unit}", 1.0
        return value, 0.5
    
    def _correct_quantity(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        digits = re.sub(r'\D', '', value)
        if digits:
            return digits, 1.0
        return value, 0.5
    
    def _correct_payment_type(self, value: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        matched, score = self.fuzzy.match_payment_type(value)
        if matched:
            return matched, score / 100.0
        return value.upper(), 0.5


class CrossColumnValidator:
    
    def __init__(self):
        self.corrector = CellCorrector()
    
    def validate_row(self, record: Dict[str, str]) -> Tuple[Dict[str, str], Dict[str, float]]:
        corrected = record.copy()
        confidences = {}
        
        for field, value in record.items():
            if value:
                corrected_value, confidence = self.corrector.correct_cell(field, value)
                corrected[field] = corrected_value
                confidences[field] = confidence
            else:
                confidences[field] = 0.0
        
        if corrected.get('D_Birth') and corrected.get('DOB'):
            if corrected['D_Birth'] != corrected['DOB']:
                if confidences.get('D_Birth', 0) >= confidences.get('DOB', 0):
                    corrected['DOB'] = corrected['D_Birth']
                else:
                    corrected['D_Birth'] = corrected['DOB']
        
        if corrected.get('State_1') and not corrected.get('Zip_1'):
            pass
        
        return corrected, confidences
