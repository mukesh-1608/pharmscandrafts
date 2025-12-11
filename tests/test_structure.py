"""
Test suite for PharmaScan structure and output validation.
"""
import unittest
import sys
import os
import json
import csv
from io import StringIO

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parser.row_reconstructor import ALL_FIELD_NAMES, RowReconstructor
from pharmascan_pipeline import PharmaScanPipeline, process_text_directly


class TestFieldStructure(unittest.TestCase):
    
    def test_all_field_names_count(self):
        self.assertEqual(len(ALL_FIELD_NAMES), 47)
    
    def test_required_fields_present(self):
        required = [
            'ImageName', 'RecordNo', 'CustomerName', 'EmailAddress',
            'City_1', 'State_1', 'Zip_1', 'PhNo_1', 'Sex_1', 'D_Birth',
            'Medicine', 'Dosage', 'TotalAmount', 'UserID'
        ]
        for field in required:
            self.assertIn(field, ALL_FIELD_NAMES)
    
    def test_empty_record_creation(self):
        reconstructor = RowReconstructor()
        record = reconstructor.create_empty_record('test.jpg', 1)
        
        self.assertEqual(len(record), len(ALL_FIELD_NAMES))
        self.assertEqual(record['ImageName'], 'test.jpg')
        self.assertEqual(record['RecordNo'], '1')
        
        for field in ALL_FIELD_NAMES:
            if field not in ['ImageName', 'RecordNo']:
                self.assertEqual(record[field], '')


class TestCSVOutput(unittest.TestCase):
    
    def test_csv_header_order(self):
        pipeline = PharmaScanPipeline()
        records = [{field: '' for field in ALL_FIELD_NAMES}]
        records[0]['UserID'] = '27791'
        records[0]['ImageName'] = 'test.jpg'
        records[0]['RecordNo'] = '1'
        
        csv_content = pipeline.generate_csv(records)
        
        lines = csv_content.strip().split('\n')
        header = lines[0]
        expected_header = ','.join(ALL_FIELD_NAMES)
        self.assertEqual(header, expected_header)
    
    def test_csv_row_count(self):
        pipeline = PharmaScanPipeline()
        records = []
        for i in range(5):
            record = {field: '' for field in ALL_FIELD_NAMES}
            record['UserID'] = str(27791 + i)
            record['ImageName'] = 'test.jpg'
            record['RecordNo'] = str(i + 1)
            records.append(record)
        
        csv_content = pipeline.generate_csv(records)
        
        lines = csv_content.strip().split('\n')
        self.assertEqual(len(lines), 6)
    
    def test_csv_column_consistency(self):
        pipeline = PharmaScanPipeline()
        records = []
        for i in range(3):
            record = {field: f'value_{i}_{j}' for j, field in enumerate(ALL_FIELD_NAMES)}
            records.append(record)
        
        csv_content = pipeline.generate_csv(records)
        
        reader = csv.reader(StringIO(csv_content))
        rows = list(reader)
        
        for row in rows:
            self.assertEqual(len(row), len(ALL_FIELD_NAMES))
    
    def test_csv_special_character_escaping(self):
        pipeline = PharmaScanPipeline()
        record = {field: '' for field in ALL_FIELD_NAMES}
        record['CustomerName'] = 'John "The Rock" Doe'
        record['Remarks'] = 'Note: contains, commas'
        record['ImageName'] = 'test.jpg'
        record['RecordNo'] = '1'
        
        csv_content = pipeline.generate_csv([record])
        
        reader = csv.reader(StringIO(csv_content))
        rows = list(reader)
        
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[1]), len(ALL_FIELD_NAMES))


class TestDebugOutput(unittest.TestCase):
    
    def test_debug_json_structure(self):
        pipeline = PharmaScanPipeline()
        
        pipeline.debug_data = {
            'raw_textract_blocks': [{'BlockType': 'LINE', 'Text': 'Test'}],
            'structured_rows': [{'row_index': 0, 'text': 'Test'}],
            'raw_records': [{'record_id': '27791', 'all_text': 'Test'}],
            'processed_records': [{'UserID': '27791'}],
            'field_confidences': [{'record_no': 1, 'user_id': '27791', 'field_confidences': {}}]
        }
        
        json_content = pipeline.generate_debug_json()
        
        data = json.loads(json_content)
        
        self.assertIn('timestamp', data)
        self.assertIn('summary', data)
        self.assertIn('raw_textract_blocks', data)
        self.assertIn('structured_rows', data)
        self.assertIn('processed_records', data)
        self.assertIn('field_confidences', data)
    
    def test_debug_summary_counts(self):
        pipeline = PharmaScanPipeline()
        
        pipeline.debug_data = {
            'raw_textract_blocks': [{'BlockType': 'LINE'}] * 100,
            'structured_rows': [{'row_index': i} for i in range(50)],
            'raw_records': [{'record_id': str(i)} for i in range(10)],
            'processed_records': [{'UserID': str(i)} for i in range(10)],
            'field_confidences': []
        }
        
        json_content = pipeline.generate_debug_json()
        data = json.loads(json_content)
        
        self.assertEqual(data['summary']['total_textract_blocks'], 100)
        self.assertEqual(data['summary']['total_structured_rows'], 50)
        self.assertEqual(data['summary']['total_raw_records'], 10)
        self.assertEqual(data['summary']['total_processed_records'], 10)


class TestTextDirectProcessing(unittest.TestCase):
    
    def test_process_single_record(self):
        sample_text = """27791 liiwjone Dtruebaalways_in_twuble@msn.com 206A Timbill Road Kremmling VA 52406 9156916875
US MALE 04/20/1959 170 162 AB+
PHENTERMINE 2 MG 90 $1.86
$258.00 $20.00 $278.00"""
        
        records = process_text_directly(sample_text, 'test.jpg')
        
        self.assertGreaterEqual(len(records), 1)
        
        if records:
            record = records[0]
            self.assertEqual(record['UserID'], '27791')
            self.assertIn('@', record.get('EmailAddress', ''))
    
    def test_process_multiple_records(self):
        sample_text = """27791 user1 test1@example.com Some Address CA 12345 5551234567
US MALE 01/01/1990 PHENTERMINE 1 MG $100.00

27792 user2 test2@example.com Another Address NY 67890 5559876543
US FEMALE 02/02/1985 XANAX 5 MG $200.00"""
        
        records = process_text_directly(sample_text, 'test.jpg')
        
        self.assertGreaterEqual(len(records), 1)


class TestRecordAlignment(unittest.TestCase):
    
    def test_all_records_same_length(self):
        sample_text = """27791 user1 test1@example.com CA 12345
27792 user2 test2@example.com NY 67890
27793 user3 test3@example.com TX 11111"""
        
        records = process_text_directly(sample_text, 'test.jpg')
        
        for record in records:
            self.assertEqual(len(record), len(ALL_FIELD_NAMES))
    
    def test_no_missing_fields(self):
        sample_text = """27791 user1 test1@example.com CA 12345"""
        
        records = process_text_directly(sample_text, 'test.jpg')
        
        if records:
            record = records[0]
            for field in ALL_FIELD_NAMES:
                self.assertIn(field, record)


if __name__ == '__main__':
    unittest.main()
