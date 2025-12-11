"""
Utility functions for PharmaScan pipeline.
"""
import re
from typing import List, Dict, Any, Tuple, Optional

US_STATES = {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas',
    'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware',
    'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho',
    'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas',
    'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
    'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi',
    'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada',
    'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
    'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma',
    'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina',
    'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah',
    'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia',
    'WI': 'Wisconsin', 'WY': 'Wyoming', 'DC': 'District of Columbia',
    'PR': 'Puerto Rico', 'VI': 'Virgin Islands', 'GU': 'Guam'
}

DRUG_DICTIONARY = [
    'PHENTERMINE', 'VALIUM', 'XANAX', 'AMBIEN', 'ADIPEX', 'KLONOPIN',
    'LORAZEPAM', 'ATIVAN', 'DIAZEPAM', 'ALPRAZOLAM', 'ZOLPIDEM',
    'CLONAZEPAM', 'TRAMADOL', 'HYDROCODONE', 'OXYCODONE', 'CODEINE',
    'VICODIN', 'PERCOCET', 'ADDERALL', 'RITALIN', 'CONCERTA',
    'VYVANSE', 'DEXEDRINE', 'MODAFINIL', 'PROVIGIL', 'SOMA',
    'CARISOPRODOL', 'FLEXERIL', 'CYCLOBENZAPRINE', 'GABAPENTIN',
    'LYRICA', 'PREGABALIN', 'PHENOBARBITAL', 'SECONAL', 'NEMBUTAL',
    'AMBIEN CR', 'LUNESTA', 'SONATA', 'RESTORIL', 'HALCION',
    'LIBRIUM', 'SERAX', 'TRANXENE', 'DALMANE', 'DORAL'
]

PAYMENT_TYPES = [
    'VISA', 'MASTERCARD', 'MASTER CARD', 'AMEX', 'AMERICAN EXPRESS',
    'DISCOVER', 'CASH', 'CHECK', 'MONEY ORDER', 'BANK', 'DEBIT',
    'CREDIT', 'PAYPAL', 'VENMO', 'ZELLE', 'WIRE', 'ACH', 'RETAIL'
]

YES_NO_KEYWORDS = ['YES', 'NO', 'Y', 'N', 'TRUE', 'FALSE', '1', '0', 'NA', 'N/A', 'N.A', 'NOI']

GENDER_KEYWORDS = ['MALE', 'FEMALE', 'M', 'F', 'OTHER']

BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'[^\x20-\x7E\n]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def extract_bounding_box(block: Dict[str, Any]) -> Optional[Dict[str, float]]:
    geometry = block.get('Geometry', {})
    bbox = geometry.get('BoundingBox', {})
    if bbox:
        return {
            'left': bbox.get('Left', 0),
            'top': bbox.get('Top', 0),
            'width': bbox.get('Width', 0),
            'height': bbox.get('Height', 0),
            'right': bbox.get('Left', 0) + bbox.get('Width', 0),
            'bottom': bbox.get('Top', 0) + bbox.get('Height', 0)
        }
    return None


def calculate_row_center(bbox: Dict[str, float]) -> float:
    return bbox['top'] + (bbox['height'] / 2)


def calculate_col_center(bbox: Dict[str, float]) -> float:
    return bbox['left'] + (bbox['width'] / 2)


def boxes_overlap_vertically(box1: Dict[str, float], box2: Dict[str, float], 
                             tolerance: float = 0.005) -> bool:
    top1, bottom1 = box1['top'], box1['bottom']
    top2, bottom2 = box2['top'], box2['bottom']
    overlap = min(bottom1, bottom2) - max(top1, top2)
    min_height = min(box1['height'], box2['height'])
    return overlap > (min_height * 0.3 - tolerance)


def is_valid_email(text: str) -> bool:
    pattern = r'^[\w.-]+@[\w.-]+\.\w{2,}$'
    return bool(re.match(pattern, text, re.IGNORECASE))


def is_valid_phone(text: str) -> bool:
    digits = re.sub(r'\D', '', text)
    return len(digits) >= 7 and len(digits) <= 11


def is_valid_zip(text: str) -> bool:
    pattern = r'^\d{5}(-\d{4})?$'
    return bool(re.match(pattern, text))


def is_valid_date(text: str) -> bool:
    patterns = [
        r'^\d{1,2}[/-]\d{1,2}[/-]\d{2,4}$',
        r'^\d{4}[/-]\d{1,2}[/-]\d{1,2}$',
        r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}$'
    ]
    for pattern in patterns:
        if re.match(pattern, text, re.IGNORECASE):
            return True
    return False


def is_valid_amount(text: str) -> bool:
    pattern = r'^\$?\d+\.?\d{0,2}$'
    return bool(re.match(pattern, text.replace(',', '')))


def is_valid_user_id(text: str) -> bool:
    return bool(re.match(r'^\d{5}$', text))


def extract_numbers(text: str) -> List[str]:
    return re.findall(r'\d+\.?\d*', text)


def merge_adjacent_words(words: List[Dict[str, Any]], 
                         max_gap: float = 0.02) -> List[Dict[str, Any]]:
    if not words:
        return []
    
    sorted_words = sorted(words, key=lambda w: w['bbox']['left'])
    merged = []
    current = sorted_words[0].copy()
    
    for i in range(1, len(sorted_words)):
        word = sorted_words[i]
        gap = word['bbox']['left'] - current['bbox']['right']
        
        if gap < max_gap:
            current['text'] += ' ' + word['text']
            current['bbox']['right'] = word['bbox']['right']
            current['bbox']['width'] = current['bbox']['right'] - current['bbox']['left']
        else:
            merged.append(current)
            current = word.copy()
    
    merged.append(current)
    return merged


def calculate_confidence(original: str, corrected: str, 
                        match_ratio: float = 1.0) -> float:
    if original == corrected:
        return 1.0
    if not original or not corrected:
        return 0.0
    return match_ratio * 0.9
