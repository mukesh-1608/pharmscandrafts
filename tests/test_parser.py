"""
Test suite for PharmaScan parser modules.
"""
import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parser.table_builder import TableBuilder, RecordBuilder
from parser.row_reconstructor import RowReconstructor
from parser.cell_corrector import CellCorrector


class TestTableBuilder(unittest.TestCase):
    
    def setUp(self):
        self.builder = TableBuilder()
    
    def test_parse_empty_response(self):
        response = {'Blocks': []}
        blocks = self.builder.parse_textract_response(response)
        self.assertEqual(len(blocks), 0)
    
    def test_parse_line_blocks(self):
        response = {
            'Blocks': [
                {
                    'BlockType': 'LINE',
                    'Text': 'Test line 1',
                    'Confidence': 99.0,
                    'Geometry': {
                        'BoundingBox': {
                            'Left': 0.1, 'Top': 0.1, 'Width': 0.5, 'Height': 0.02
                        }
                    }
                },
                {
                    'BlockType': 'LINE',
                    'Text': 'Test line 2',
                    'Confidence': 99.0,
                    'Geometry': {
                        'BoundingBox': {
                            'Left': 0.1, 'Top': 0.15, 'Width': 0.5, 'Height': 0.02
                        }
                    }
                }
            ]
        }
        blocks = self.builder.parse_textract_response(response)
        self.assertEqual(len(blocks), 2)
    
    def test_cluster_into_rows(self):
        response = {
            'Blocks': [
                {
                    'BlockType': 'WORD',
                    'Text': 'Hello',
                    'Confidence': 99.0,
                    'Geometry': {
                        'BoundingBox': {
                            'Left': 0.1, 'Top': 0.1, 'Width': 0.1, 'Height': 0.02
                        }
                    }
                },
                {
                    'BlockType': 'WORD',
                    'Text': 'World',
                    'Confidence': 99.0,
                    'Geometry': {
                        'BoundingBox': {
                            'Left': 0.25, 'Top': 0.1, 'Width': 0.1, 'Height': 0.02
                        }
                    }
                },
                {
                    'BlockType': 'WORD',
                    'Text': 'NextLine',
                    'Confidence': 99.0,
                    'Geometry': {
                        'BoundingBox': {
                            'Left': 0.1, 'Top': 0.2, 'Width': 0.15, 'Height': 0.02
                        }
                    }
                }
            ]
        }
        blocks = self.builder.parse_textract_response(response)
        rows = self.builder.cluster_into_rows(blocks)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0]), 2)
        self.assertEqual(len(rows[1]), 1)


class TestRecordBuilder(unittest.TestCase):
    
    def setUp(self):
        self.builder = RecordBuilder()
    
    def test_is_record_start_with_id_and_email(self):
        text = "27791 liiwjone Dtruebaalways_in_twuble@msn.com"
        self.assertTrue(self.builder.is_record_start(text))
    
    def test_is_record_start_without_email(self):
        text = "27791 some other text without email"
        self.assertFalse(self.builder.is_record_start(text))
    
    def test_extract_record_id(self):
        text = "27791 liiwjone Dtruebaalways_in_twuble@msn.com"
        record_id = self.builder.extract_record_id(text)
        self.assertEqual(record_id, "27791")
    
    def test_extract_record_id_no_match(self):
        text = "No ID here just text"
        record_id = self.builder.extract_record_id(text)
        self.assertIsNone(record_id)


class TestRowReconstructor(unittest.TestCase):
    
    def setUp(self):
        self.reconstructor = RowReconstructor()
    
    def test_extract_emails(self):
        text = "Contact: user@example.com and other@test.org"
        emails = self.reconstructor.extract_emails(text)
        self.assertEqual(len(emails), 2)
        self.assertIn('user@example.com', emails)
    
    def test_extract_user_id(self):
        text = "27791 Some name email@test.com"
        user_id = self.reconstructor.extract_user_id(text)
        self.assertEqual(user_id, "27791")
    
    def test_extract_dates(self):
        text = "Born on 04/20/1959 and updated 11/23/1952"
        dates = self.reconstructor.extract_dates(text)
        self.assertGreaterEqual(len(dates), 1)
    
    def test_extract_zips(self):
        text = "Location: CA 52406 and NY 24224"
        zips = self.reconstructor.extract_zips(text)
        self.assertEqual(len(zips), 2)
    
    def test_extract_state(self):
        text = "Address CA 52406"
        state = self.reconstructor.extract_state(text)
        self.assertEqual(state, "CA")
    
    def test_extract_gender(self):
        text = "US MALE 04/20/1959"
        gender = self.reconstructor.extract_gender(text)
        self.assertEqual(gender, "MALE")
    
    def test_extract_drug(self):
        text = "Prescribed PHENTERMINE 37.5 MG"
        drug = self.reconstructor.extract_drug(text)
        self.assertEqual(drug, "PHENTERMINE")
    
    def test_extract_dosage(self):
        text = "Take 37.5 MG daily"
        dosage = self.reconstructor.extract_dosage(text)
        self.assertEqual(dosage, "37.5 MG")


class TestCellCorrector(unittest.TestCase):
    
    def setUp(self):
        self.corrector = CellCorrector()
    
    def test_correct_user_id(self):
        corrected, conf = self.corrector.correct_cell('UserID', '27791')
        self.assertEqual(corrected, '27791')
        self.assertEqual(conf, 1.0)
    
    def test_correct_email(self):
        corrected, conf = self.corrector.correct_cell('EmailAddress', ' TEST@EXAMPLE.COM ')
        self.assertEqual(corrected, 'test@example.com')
    
    def test_correct_phone(self):
        corrected, conf = self.corrector.correct_cell('PhNo_1', '9156916875')
        self.assertEqual(len(corrected), 10)
    
    def test_correct_state(self):
        corrected, conf = self.corrector.correct_cell('State_1', 'CA')
        self.assertEqual(corrected, 'CA')
    
    def test_correct_gender(self):
        corrected, conf = self.corrector.correct_cell('Sex_1', 'MALE')
        self.assertEqual(corrected, 'MALE')
    
    def test_correct_drug(self):
        corrected, conf = self.corrector.correct_cell('Medicine', 'PHENTERMINE')
        self.assertEqual(corrected, 'PHENTERMINE')


if __name__ == '__main__':
    unittest.main()
