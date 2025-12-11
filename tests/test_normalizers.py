"""
Test suite for PharmaScan normalizers.
"""
import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parser.value_normalizer import ValueNormalizer
from parser.validators import FieldValidator, validate_field


class TestValueNormalizer(unittest.TestCase):
    
    def setUp(self):
        self.normalizer = ValueNormalizer()
    
    def test_normalize_name_simple(self):
        result, conf = self.normalizer.normalize_name("john doe")
        self.assertEqual(result, "John Doe")
    
    def test_normalize_name_with_suffix(self):
        result, conf = self.normalizer.normalize_name("john doe jr")
        self.assertEqual(result, "John Doe JR")
    
    def test_normalize_email(self):
        result, conf = self.normalizer.normalize_email("  TEST@EXAMPLE.COM  ")
        self.assertEqual(result, "test@example.com")
    
    def test_normalize_email_with_typo(self):
        result, conf = self.normalizer.normalize_email("test@example,com")
        self.assertEqual(result, "test@example.com")
    
    def test_normalize_phone_10_digits(self):
        result, conf = self.normalizer.normalize_phone("9156916875")
        self.assertEqual(result, "9156916875")
        self.assertEqual(conf, 1.0)
    
    def test_normalize_phone_11_digits(self):
        result, conf = self.normalizer.normalize_phone("19156916875")
        self.assertEqual(result, "9156916875")
    
    def test_normalize_date_mmddyyyy(self):
        result, conf = self.normalizer.normalize_date("04/20/1959")
        self.assertEqual(result, "04/20/1959")
    
    def test_normalize_date_with_day_prefix(self):
        result, conf = self.normalizer.normalize_date("Monday, 04/20/1959")
        self.assertEqual(result, "04/20/1959")
    
    def test_normalize_state_code(self):
        result, conf = self.normalizer.normalize_state("CA")
        self.assertEqual(result, "CA")
        self.assertEqual(conf, 1.0)
    
    def test_normalize_state_full_name(self):
        result, conf = self.normalizer.normalize_state("California")
        self.assertEqual(result, "CA")
    
    def test_normalize_zip(self):
        result, conf = self.normalizer.normalize_zip("52406")
        self.assertEqual(result, "52406")
    
    def test_normalize_amount_with_dollar(self):
        result, conf = self.normalizer.normalize_amount("$258.00")
        self.assertEqual(result, "$258.00")
    
    def test_normalize_amount_without_dollar(self):
        result, conf = self.normalizer.normalize_amount("258.00")
        self.assertEqual(result, "$258.00")
    
    def test_normalize_drug_exact(self):
        result, conf = self.normalizer.normalize_drug("PHENTERMINE")
        self.assertEqual(result, "PHENTERMINE")
        self.assertEqual(conf, 1.0)
    
    def test_normalize_drug_fuzzy(self):
        result, conf = self.normalizer.normalize_drug("PHENTERMNE")
        self.assertEqual(result, "PHENTERMINE")
        self.assertGreaterEqual(conf, 0.75)
    
    def test_normalize_dosage(self):
        result, conf = self.normalizer.normalize_dosage("37.5 mg")
        self.assertEqual(result, "37.5 MG")
    
    def test_normalize_gender_male(self):
        result, conf = self.normalizer.normalize_gender("MALE")
        self.assertEqual(result, "MALE")
    
    def test_normalize_gender_female(self):
        result, conf = self.normalizer.normalize_gender("F")
        self.assertEqual(result, "FEMALE")
    
    def test_normalize_yes_no_yes(self):
        result, conf = self.normalizer.normalize_yes_no("YES")
        self.assertEqual(result, "YES")
    
    def test_normalize_yes_no_no(self):
        result, conf = self.normalizer.normalize_yes_no("NO")
        self.assertEqual(result, "NO")
    
    def test_normalize_yes_no_na(self):
        result, conf = self.normalizer.normalize_yes_no("N/A")
        self.assertEqual(result, "NO")
    
    def test_normalize_payment_type(self):
        result, conf = self.normalizer.normalize_payment_type("VISA")
        self.assertEqual(result, "VISA")


class TestFieldValidator(unittest.TestCase):
    
    def setUp(self):
        self.validator = FieldValidator()
    
    def test_validate_user_id_valid(self):
        is_valid, value, conf = self.validator.validate_user_id("27791")
        self.assertTrue(is_valid)
        self.assertEqual(value, "27791")
    
    def test_validate_email_valid(self):
        is_valid, value, conf = self.validator.validate_email("test@example.com")
        self.assertTrue(is_valid)
    
    def test_validate_email_invalid(self):
        is_valid, value, conf = self.validator.validate_email("not an email")
        self.assertFalse(is_valid)
    
    def test_validate_phone_valid(self):
        is_valid, value, conf = self.validator.validate_phone("9156916875")
        self.assertTrue(is_valid)
    
    def test_validate_date_valid(self):
        is_valid, value, conf = self.validator.validate_date("04/20/1959")
        self.assertTrue(is_valid)
    
    def test_validate_state_valid(self):
        is_valid, value, conf = self.validator.validate_state("CA")
        self.assertTrue(is_valid)
        self.assertEqual(value, "CA")
    
    def test_validate_zip_valid(self):
        is_valid, value, conf = self.validator.validate_zip("52406")
        self.assertTrue(is_valid)
    
    def test_validate_gender_male(self):
        is_valid, value, conf = self.validator.validate_gender("MALE")
        self.assertTrue(is_valid)
        self.assertEqual(value, "MALE")
    
    def test_validate_yes_no_yes(self):
        is_valid, value, conf = self.validator.validate_yes_no("YES")
        self.assertTrue(is_valid)
        self.assertEqual(value, "YES")
    
    def test_validate_amount_valid(self):
        is_valid, value, conf = self.validator.validate_amount("$258.00")
        self.assertTrue(is_valid)
    
    def test_validate_drug_valid(self):
        is_valid, value, conf = self.validator.validate_drug("PHENTERMINE")
        self.assertTrue(is_valid)
    
    def test_validate_dosage_valid(self):
        is_valid, value, conf = self.validator.validate_dosage("37.5 MG")
        self.assertTrue(is_valid)
    
    def test_validate_blood_group_valid(self):
        is_valid, value, conf = self.validator.validate_blood_group("O+")
        self.assertTrue(is_valid)
    
    def test_validate_payment_type_valid(self):
        is_valid, value, conf = self.validator.validate_payment_type("VISA")
        self.assertTrue(is_valid)


class TestValidateFieldFunction(unittest.TestCase):
    
    def test_validate_field_user_id(self):
        is_valid, value, conf = validate_field('UserID', '27791')
        self.assertTrue(is_valid)
    
    def test_validate_field_email(self):
        is_valid, value, conf = validate_field('EmailAddress', 'test@example.com')
        self.assertTrue(is_valid)
    
    def test_validate_field_unknown(self):
        is_valid, value, conf = validate_field('UnknownField', 'some value')
        self.assertTrue(is_valid)
        self.assertEqual(value, 'some value')


if __name__ == '__main__':
    unittest.main()
