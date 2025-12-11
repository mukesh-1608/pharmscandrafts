"""
Row reconstructor for PharmaScan pipeline.
Reconstructs complete records from Textract data using pattern matching.
"""
import re
from typing import Dict, Any, List, Optional, Tuple
from .utils import (
    US_STATES, DRUG_DICTIONARY, PAYMENT_TYPES, clean_text,
    is_valid_email, is_valid_phone, is_valid_zip, is_valid_date
)
from .cell_corrector import CellCorrector


ALL_FIELD_NAMES = [
    "ImageName", "RecordNo", "CustomerName", "EmailAddress", "ResAddress",
    "City_1", "State_1", "Zip_1", "PhNo_1", "Country_1", "Sex_1", "D_Birth",
    "Height", "Weight", "Blood_Group", "Alcoholic", "Smoker", "PastSug",
    "Diabetic", "Allergiesd", "BillingName", "ShipperName", "City_2", "State_2",
    "Zip_2", "Country_2", "PhNo_2", "CardName", "ShippingCost", "TotalAmount",
    "Remarks", "PloicyNo", "D_B_Life_Assure", "P_Inst", "Name_P_Holder",
    "STM_Name", "STM_Code", "Medicine", "Dosage", "Tablets", "PillRate",
    "Cost", "DOB", "Sex_2", "UserID", "CreateDate", "UpdateDate"
]


class RowReconstructor:
    
    def __init__(self):
        self.corrector = CellCorrector()
        self.email_pattern = re.compile(r'[\w.-]+@[\w.-]+\.\w+', re.IGNORECASE)
        self.phone_pattern = re.compile(r'\b(\d{10}|\d{7})\b')
        self.date_pattern = re.compile(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b')
        self.zip_pattern = re.compile(r'\b(\d{5})(-\d{4})?\b')
        self.amount_pattern = re.compile(r'\$\d+\.?\d{0,2}')
        self.user_id_pattern = re.compile(r'^(\d{5})\b')
        self.dosage_pattern = re.compile(r'(\d+\.?\d*)\s*(MG|MCG|G|ML)', re.IGNORECASE)
    
    def create_empty_record(self, image_name: str = '', record_no: int = 0) -> Dict[str, str]:
        record = {field: '' for field in ALL_FIELD_NAMES}
        record['ImageName'] = image_name
        record['RecordNo'] = str(record_no)
        return record
    
    def extract_user_id(self, text: str) -> Optional[str]:
        match = self.user_id_pattern.match(text.strip())
        if match:
            return match.group(1)
        return None
    
    def extract_emails(self, text: str) -> List[str]:
        return self.email_pattern.findall(text)
    
    def extract_phones(self, text: str) -> List[str]:
        digits_only = re.sub(r'\D', '', text)
        phones = []
        
        patterns = [
            r'\b(\d{10})\b',
            r'(\d{3})[-.\s]?(\d{3})[-.\s]?(\d{4})',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    phone = ''.join(match)
                else:
                    phone = match
                if len(phone) >= 7 and phone not in phones:
                    phones.append(phone)
        
        return phones
    
    def extract_dates(self, text: str) -> List[str]:
        dates = []
        
        day_date = re.findall(
            r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            text, re.IGNORECASE
        )
        for day, date in day_date:
            dates.append(date)
        
        simple_dates = self.date_pattern.findall(text)
        for date in simple_dates:
            if date not in dates:
                dates.append(date)
        
        return dates
    
    def extract_zips(self, text: str) -> List[str]:
        zips = []
        matches = self.zip_pattern.findall(text)
        for match in matches:
            zip_code = match[0]
            if len(zip_code) == 5:
                zips.append(zip_code)
        return zips
    
    def extract_amounts(self, text: str) -> List[str]:
        return self.amount_pattern.findall(text)
    
    def extract_state(self, text: str) -> Optional[str]:
        words = text.upper().split()
        common_words = {'IN', 'OR', 'ME', 'OK', 'HI', 'ID', 'LA', 'DE', 'DC'}
        
        for word in words:
            if word in US_STATES and word not in common_words:
                return word
        
        state_zip_match = re.search(r'\b([A-Z]{2})\s+\d{5}\b', text.upper())
        if state_zip_match:
            state = state_zip_match.group(1)
            if state in US_STATES:
                return state
        
        for word in words:
            if word in US_STATES and word in common_words:
                idx = words.index(word)
                if idx + 1 < len(words) and re.match(r'^\d{5}$', words[idx + 1]):
                    return word
        
        return None
    
    def extract_gender(self, text: str) -> Optional[str]:
        text_upper = text.upper()
        if 'FEMALE' in text_upper:
            return 'FEMALE'
        elif 'MALE' in text_upper:
            return 'MALE'
        return None
    
    def extract_drug(self, text: str) -> Optional[str]:
        text_upper = text.upper()
        for drug in DRUG_DICTIONARY:
            if drug in text_upper:
                return drug
        return None
    
    def extract_dosage(self, text: str) -> Optional[str]:
        match = self.dosage_pattern.search(text)
        if match:
            return f"{match.group(1)} {match.group(2).upper()}"
        return None
    
    def extract_payment_type(self, text: str) -> Optional[str]:
        text_upper = text.upper()
        for ptype in PAYMENT_TYPES:
            if ptype in text_upper:
                return ptype
        return None
    
    def extract_yes_no(self, text: str) -> Optional[str]:
        text_upper = text.upper().strip()
        if text_upper in ['YES', 'Y', 'TRUE', '1']:
            return 'YES'
        elif text_upper in ['NO', 'N', 'FALSE', '0', 'NA', 'N/A', 'NOI', 'NOE']:
            return 'NO'
        return None
    
    def extract_name_between_id_and_email(self, text: str, user_id: str, email: str) -> str:
        try:
            id_pos = text.find(user_id)
            email_pos = text.find(email)
            
            if id_pos >= 0 and email_pos > id_pos:
                name_section = text[id_pos + len(user_id):email_pos].strip()
                name_section = re.sub(r'[^a-zA-Z\s.\'-]', '', name_section)
                name_section = re.sub(r'\s+', ' ', name_section).strip()
                return name_section
        except:
            pass
        return ''
    
    def extract_city_before_state(self, text: str, state: str) -> str:
        try:
            state_pos = text.upper().find(state)
            if state_pos > 0:
                before = text[:state_pos].strip()
                words = before.split()
                if words:
                    last_words = []
                    for word in reversed(words):
                        if re.match(r'^[A-Za-z]+$', word):
                            last_words.insert(0, word)
                            if len(last_words) >= 2:
                                break
                        else:
                            break
                    if last_words:
                        return ' '.join(last_words)
        except:
            pass
        return ''
    
    def reconstruct_record(self, raw_record: Dict[str, Any], 
                           image_name: str = '', 
                           record_no: int = 0) -> Dict[str, str]:
        record = self.create_empty_record(image_name, record_no)
        
        all_text = raw_record.get('all_text', '')
        record_id = raw_record.get('record_id', '')
        
        if record_id:
            record['UserID'] = record_id
        else:
            extracted_id = self.extract_user_id(all_text)
            if extracted_id:
                record['UserID'] = extracted_id
        
        emails = self.extract_emails(all_text)
        if emails:
            record['EmailAddress'] = emails[0].lower()
        
        if record['UserID'] and record['EmailAddress']:
            name = self.extract_name_between_id_and_email(all_text, record['UserID'], record['EmailAddress'])
            if name:
                record['CustomerName'] = name
        
        phones = self.extract_phones(all_text)
        if phones:
            seen = set()
            unique_phones = []
            for p in phones:
                if p != record['UserID'] and p not in seen:
                    unique_phones.append(p)
                    seen.add(p)
            
            if unique_phones:
                record['PhNo_1'] = unique_phones[0]
            if len(unique_phones) > 1:
                record['PhNo_2'] = unique_phones[1]
        
        dates = self.extract_dates(all_text)
        if dates:
            record['D_Birth'] = dates[0]
            record['DOB'] = dates[0]
            if len(dates) > 1:
                record['CreateDate'] = dates[1]
        
        zips = self.extract_zips(all_text)
        valid_zips = [z for z in zips if z != record['UserID']]
        if valid_zips:
            record['Zip_1'] = valid_zips[0]
            if len(valid_zips) > 1:
                record['Zip_2'] = valid_zips[1]
        
        state = self.extract_state(all_text)
        if state:
            record['State_1'] = state
            city = self.extract_city_before_state(all_text, state)
            if city:
                record['City_1'] = city
        
        gender = self.extract_gender(all_text)
        if gender:
            record['Sex_1'] = gender
        
        drug = self.extract_drug(all_text)
        if drug:
            record['Medicine'] = drug
        
        dosage = self.extract_dosage(all_text)
        if dosage:
            record['Dosage'] = dosage
        
        amounts = self.extract_amounts(all_text)
        if amounts:
            record['TotalAmount'] = amounts[-1]
            if len(amounts) >= 2:
                record['Cost'] = amounts[0]
        
        payment = self.extract_payment_type(all_text)
        if payment:
            record['CardName'] = payment
        
        for yes_no_field in ['Alcoholic', 'Smoker', 'PastSug', 'Diabetic', 'Allergiesd']:
            words = all_text.upper().split()
            for i, word in enumerate(words):
                if word in ['YES', 'NO', 'Y', 'N', 'NA', 'N/A', 'NOI', 'NOE']:
                    pass
        
        self._extract_additional_fields(record, all_text)
        
        for field, value in record.items():
            if value:
                corrected, _ = self.corrector.correct_cell(field, value)
                record[field] = corrected
        
        return record
    
    def _extract_additional_fields(self, record: Dict[str, str], text: str):
        height_patterns = [
            r"\b(\d)['\u2019](\d{1,2})[\"\u201d]?\b",
            r"\b(\d{3})\s*cm\b",
            r"(?:height|ht)[:\s]+(\d{2,3})",
        ]
        for pattern in height_patterns:
            height_match = re.search(pattern, text, re.IGNORECASE)
            if height_match:
                record['Height'] = height_match.group(0)
                break
        
        weight_match = re.search(r'\b(\d{2,3})\s*(lbs?|kg|kgs)\b', text, re.IGNORECASE)
        if weight_match:
            record['Weight'] = weight_match.group(0)
        
        blood_match = re.search(r'\b(A|B|AB|O)[+-]\b', text.upper())
        if blood_match:
            record['Blood_Group'] = blood_match.group(0)
        
        stm_code_match = re.search(r'\b(BaX_\w+[-_]\d+)\b', text, re.IGNORECASE)
        if stm_code_match:
            record['STM_Code'] = stm_code_match.group(1)
        
        yt_match = re.search(r'\b(Yt_i7-Un-\d+|yWzX_\d+[-_]\d+)\b', text, re.IGNORECASE)
        if yt_match:
            record['PloicyNo'] = yt_match.group(1)
        
        tablet_match = re.search(r'(?:tablets?|pills?|qty)[:\s]*(\d{2,3})\b|\b(\d{2,3})\s*(tablets?|pills?)\b', text, re.IGNORECASE)
        if tablet_match:
            val = tablet_match.group(1) or tablet_match.group(2)
            if val and 30 <= int(val) <= 180:
                record['Tablets'] = val
