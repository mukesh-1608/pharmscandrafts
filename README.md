# PharmaScan Pipeline

Advanced AWS Textract post-processing pipeline for pharmaceutical table parsing with 100% accuracy goal.

## Overview

PharmaScan is a robust backend system that processes scanned pharmaceutical table images using AWS Textract and applies advanced post-processing to achieve perfect data extraction accuracy.

## Features

- **AWS Textract Integration**: Uses AWS Textract as the core OCR engine
- **Geometric Table Reconstruction**: Rebuilds table structure using bounding box coordinates
- **Row Clustering**: Groups text blocks into rows using Y-axis distance heuristics
- **Column Alignment**: Aligns columns using median X-axis boundaries
- **Fuzzy Matching**: Corrects OCR errors using RapidFuzz against known dictionaries
- **Data Validation**: Validates and normalizes all field types
- **Multi-format Date Parsing**: Handles various date formats
- **Drug Name Correction**: Fuzzy matches against pharmaceutical dictionary
- **Confidence Scoring**: Assigns confidence to each corrected field

## Installation

### Prerequisites

- Python 3.11+
- AWS credentials configured (for Textract API access)

### Install Dependencies

```bash
pip install boto3 pandas rapidfuzz python-dateutil regex
```

Or use the requirements:

```bash
pip install -r requirements.txt
```

### AWS Configuration

Set your AWS credentials as environment variables:

```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_REGION=us-east-1
```

## Usage

### Process Images with AWS Textract

```bash
python pharmascan_pipeline.py image1.jpg image2.jpg --output output/
```

### Process from Pre-existing Textract JSON

```bash
python pharmascan_pipeline.py --json textract_response.json --output output/
```

### Run Tests

```bash
python pharmascan_pipeline.py --test
```

### Python API

```python
from pharmascan_pipeline import PharmaScanPipeline

# Initialize pipeline
pipeline = PharmaScanPipeline()

# Process images
result = pipeline.run_pipeline(['image1.jpg', 'image2.jpg'], 'output/')

print(f"Processed {result['total_records']} records")
print(f"CSV: {result['csv_path']}")
print(f"Debug: {result['debug_path']}")
```

### Process Text Directly

```python
from pharmascan_pipeline import process_text_directly

raw_text = """27791 liiwjone Dtruebaalways_in_twuble@msn.com 206A Timbill Road
Kremmling VA 52406 9156916875 US MALE 04/20/1959
PHENTERMINE 2 MG 90 $1.86 $258.00 $20.00 $278.00"""

records = process_text_directly(raw_text, 'sample.jpg')
```

## Output Structure

### output/output.csv

Clean, structured CSV with all 47 fields per record:
- ImageName, RecordNo, CustomerName, EmailAddress, ResAddress
- City_1, State_1, Zip_1, PhNo_1, Country_1
- Sex_1, D_Birth, Height, Weight, Blood_Group
- Alcoholic, Smoker, PastSug, Diabetic, Allergiesd
- BillingName, ShipperName, City_2, State_2, Zip_2
- Country_2, PhNo_2, CardName, ShippingCost, TotalAmount
- Remarks, PloicyNo, D_B_Life_Assure, P_Inst, Name_P_Holder
- STM_Name, STM_Code, Medicine, Dosage, Tablets
- PillRate, Cost, DOB, Sex_2, UserID, CreateDate, UpdateDate

### output/output_debug.json

Debug file containing:
- Raw Textract blocks
- Post-processed cells
- Confidence per field
- Row/column positions
- Processing summary

## Module Structure

```
parser/
├── __init__.py          # Module exports
├── utils.py             # Utility functions, constants, dictionaries
├── validators.py        # Field validators
├── value_normalizer.py  # Data normalization
├── table_builder.py     # Table reconstruction from Textract blocks
├── cell_corrector.py    # Fuzzy matching and error correction
└── row_reconstructor.py # Record field extraction

tests/
├── __init__.py
├── test_parser.py       # Parser module tests
├── test_normalizers.py  # Normalizer and validator tests
└── test_structure.py    # Output structure tests

output/                  # Generated output files
├── output.csv
└── output_debug.json

pharmascan_pipeline.py   # Main pipeline entry point
```

## Supported Field Types

| Field Type | Validation | Normalization |
|------------|------------|---------------|
| UserID | 5-digit number | Extract digits |
| Email | RFC5322 pattern | Lowercase, fix typos |
| Name | Alphabetic | Title case |
| Phone | 7-11 digits | 10-digit format |
| Date | MM/DD/YYYY | Normalize format |
| State | US state code | 2-letter uppercase |
| ZIP | 5 or 9 digits | 5-digit format |
| Gender | MALE/FEMALE | Uppercase |
| Amount | Currency | $X.XX format |
| Drug | Pharma dictionary | Fuzzy match |
| Dosage | Number + unit | X.X MG format |
| Yes/No | Boolean | YES/NO |

## Testing

Run the full test suite:

```bash
python -m pytest tests/ -v
```

Or run individual test files:

```bash
python tests/test_parser.py
python tests/test_normalizers.py
python tests/test_structure.py
```

## Error Correction Pipeline

1. **Textract Post-Processing**
   - Parse raw blocks with geometry
   - Sort by coordinates
   - Cluster into rows

2. **Table Reconstruction**
   - Detect column boundaries
   - Assign column indices
   - Build structured rows

3. **Record Segmentation**
   - Detect record starts (5-digit ID + email)
   - Group rows into records

4. **Field Extraction**
   - Pattern-based extraction
   - Context-aware parsing

5. **Fuzzy Correction**
   - Levenshtein matching for drugs, states
   - Confidence scoring

6. **Validation**
   - Type-specific validators
   - Cross-column consistency checks

## License

Internal use only.
