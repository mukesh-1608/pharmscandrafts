#!/usr/bin/env python3
"""
PharmaScan Pipeline Runner
Runs the pipeline on sample images and outputs results.
"""
import os
import sys
import json
from datetime import datetime

from pharmascan_pipeline import PharmaScanPipeline, process_text_directly
from parser.row_reconstructor import ALL_FIELD_NAMES


def run_sample_demo():
    print("=" * 70)
    print("PharmaScan Pipeline - Sample Data Processing Demo")
    print("=" * 70)
    print()
    
    sample_records = [
        """27791 liiwjone Dtrueba always_in_twuble@msn.com 206A Timbill Road Kremmling VA 52406 9156916875
US MALE 04/20/1959 170 162 AB+
9636247548 NO NO NO NO Zc_Bqn-1635 04/20/1959 $100.00 liiwjone Dtrueba
Fmangin Mveber BaX_01aCp_163528 04/20/1959 MALE Visa XANAX 2 MG 90 $1.86
$258.00 $20.00 $278.00""",

        """27792 It Drrmccoy always_inn@yahoo.com 3408 Couragi Ct Elk Grove IL 82196 1586135840 US
FEMALE Thursday, 01/22/1959 170 178 B+ It Drrmccoy Palewitt Welikala Modesto TX
94258 US 9855442948 YES NO YES NO Yt_i7-Un-5502 Thursday, 01/22/1959
$100.00 It Drrmccoy Fama Mrounds BaX_01aCp_136228 N.A FEMALE Master Card
180 $1.90 $171.00 $20.00 $191.00 VALIUM 37.5 MG""",

        """27793 Jay Dtivener always2tired2@yahoo.com 5471 hodginvilli rd Findlay TX 72814 7773260143 US
FEMALE 11/23/1952 182 170 O+ Jay Dtivener Pbiondich Carlaskaates mexico OH 63532 US
N.A YES YES YES NO N12aXp829 11/23/1952 $250.00 Jay Dtivener Fluoromd
Mutchd BaX_01acM-22516 11/23/1952 FEMALE Retail N.A 37.5 MG 60 $4.17 $375.00 $20.00
$395.00 PHENTERMINE"""
    ]
    
    os.makedirs('output', exist_ok=True)
    
    all_records = []
    
    for idx, sample_text in enumerate(sample_records, 1):
        print(f"Processing Sample Record {idx}...")
        records = process_text_directly(sample_text, f'sample_{idx}.jpg')
        
        if records:
            record = records[0]
            all_records.append(record)
            
            print(f"  User ID: {record.get('UserID', 'N/A')}")
            print(f"  Name: {record.get('CustomerName', 'N/A')}")
            print(f"  Email: {record.get('EmailAddress', 'N/A')}")
            print(f"  State: {record.get('State_1', 'N/A')}")
            print(f"  Phone: {record.get('PhNo_1', 'N/A')}")
            print(f"  DOB: {record.get('DOB', 'N/A')}")
            print(f"  Medicine: {record.get('Medicine', 'N/A')}")
            print(f"  Dosage: {record.get('Dosage', 'N/A')}")
            print(f"  Total Amount: {record.get('TotalAmount', 'N/A')}")
            print()
    
    print("=" * 70)
    print("Generating Output Files...")
    print("=" * 70)
    
    pipeline = PharmaScanPipeline()
    
    csv_path = 'output/output.csv'
    pipeline.generate_csv(all_records, csv_path)
    
    pipeline.debug_data = {
        'raw_textract_blocks': [],
        'structured_rows': [],
        'raw_records': [{'record_id': r.get('UserID'), 'all_text': 'sample'} for r in all_records],
        'processed_records': all_records,
        'field_confidences': []
    }
    debug_path = 'output/output_debug.json'
    pipeline.generate_debug_json(debug_path)
    
    print()
    print("=" * 70)
    print("PIPELINE COMPLETE")
    print("=" * 70)
    print(f"  Total Records Processed: {len(all_records)}")
    print(f"  CSV Output: {csv_path}")
    print(f"  Debug JSON: {debug_path}")
    print(f"  Fields per Record: {len(ALL_FIELD_NAMES)}")
    print()
    
    print("Sample CSV Row:")
    if all_records:
        record = all_records[0]
        for i, field in enumerate(ALL_FIELD_NAMES[:15]):
            print(f"  {field}: {record.get(field, '')}")
        print("  ...")
    
    return len(all_records)


def run_tests():
    print("=" * 70)
    print("Running PharmaScan Test Suite...")
    print("=" * 70)
    
    import subprocess
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', 'tests/', '-v', '--tb=short'],
        capture_output=True,
        text=True
    )
    
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    return result.returncode


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--test':
        sys.exit(run_tests())
    else:
        run_sample_demo()
