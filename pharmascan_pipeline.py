"""
PharmaScan Pipeline
Full Textract -> Parsing -> Correction -> CSV pipeline
"""
import os
import sys
import json
import csv
import boto3
from datetime import datetime
from typing import Dict, Any, List, Optional
import pandas as pd

from parser.table_builder import TableBuilder, RecordBuilder
from parser.row_reconstructor import RowReconstructor, ALL_FIELD_NAMES
from parser.cell_corrector import CellCorrector, CrossColumnValidator
from parser.value_normalizer import ValueNormalizer
from parser.utils import clean_text


class PharmaScanPipeline:
    
    def __init__(self, aws_region: str = None):
        self.region = aws_region or os.environ.get('AWS_REGION', 'us-east-1')
        
        try:
            self.textract_client = boto3.client('textract', region_name=self.region)
        except Exception as e:
            print(f"Warning: Could not initialize AWS Textract client: {e}")
            self.textract_client = None
        
        self.table_builder = TableBuilder()
        self.record_builder = RecordBuilder()
        self.row_reconstructor = RowReconstructor()
        self.cell_corrector = CellCorrector()
        self.cross_validator = CrossColumnValidator()
        self.normalizer = ValueNormalizer()
        
        self.debug_data = {
            'raw_textract_blocks': [],
            'structured_rows': [],
            'raw_records': [],
            'processed_records': [],
            'field_confidences': []
        }
    
    def process_image_with_textract(self, image_path: str) -> Dict[str, Any]:
        if self.textract_client is None:
            raise ValueError("AWS Textract client not initialized. Check AWS credentials.")
        
        with open(image_path, 'rb') as f:
            image_bytes = f.read()
        
        response = self.textract_client.detect_document_text(
            Document={'Bytes': image_bytes}
        )
        
        self.debug_data['raw_textract_blocks'] = response.get('Blocks', [])
        
        return response
    
    def extract_text_from_response(self, response: Dict[str, Any]) -> str:
        blocks = response.get('Blocks', [])
        lines = []
        
        for block in blocks:
            if block.get('BlockType') == 'LINE':
                lines.append(block.get('Text', ''))
        
        return '\n'.join(lines)
    
    def build_structured_table(self, response: Dict[str, Any]) -> List[Dict[str, Any]]:
        structured_rows = self.table_builder.process(response)
        self.debug_data['structured_rows'] = structured_rows
        return structured_rows
    
    def segment_into_records(self, structured_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        raw_records = self.record_builder.segment_records(structured_rows)
        self.debug_data['raw_records'] = raw_records
        return raw_records
    
    def reconstruct_record_fields(self, raw_record: Dict[str, Any], 
                                   image_name: str, 
                                   record_no: int) -> Dict[str, str]:
        return self.row_reconstructor.reconstruct_record(raw_record, image_name, record_no)
    
    def validate_and_correct_record(self, record: Dict[str, str]) -> tuple:
        corrected_record, confidences = self.cross_validator.validate_row(record)
        return corrected_record, confidences
    
    def process_image(self, image_path: str, 
                      image_name: str = None,
                      start_record_no: int = 1) -> List[Dict[str, str]]:
        if image_name is None:
            image_name = os.path.basename(image_path)
        
        print(f"Processing image: {image_path}")
        
        response = self.process_image_with_textract(image_path)
        
        structured_rows = self.build_structured_table(response)
        print(f"  Found {len(structured_rows)} text rows")
        
        raw_records = self.segment_into_records(structured_rows)
        print(f"  Segmented into {len(raw_records)} records")
        
        processed_records = []
        all_confidences = []
        
        for idx, raw_record in enumerate(raw_records):
            record = self.reconstruct_record_fields(
                raw_record, 
                image_name, 
                start_record_no + idx
            )
            
            corrected_record, confidences = self.validate_and_correct_record(record)
            
            processed_records.append(corrected_record)
            all_confidences.append({
                'record_no': start_record_no + idx,
                'user_id': corrected_record.get('UserID', ''),
                'field_confidences': confidences
            })
        
        self.debug_data['processed_records'] = processed_records
        self.debug_data['field_confidences'] = all_confidences
        
        print(f"  Successfully processed {len(processed_records)} records")
        
        return processed_records
    
    def process_from_textract_json(self, json_path: str,
                                    image_name: str = 'unknown',
                                    start_record_no: int = 1) -> List[Dict[str, str]]:
        with open(json_path, 'r') as f:
            response = json.load(f)
        
        self.debug_data['raw_textract_blocks'] = response.get('Blocks', [])
        
        structured_rows = self.build_structured_table(response)
        print(f"  Found {len(structured_rows)} text rows")
        
        raw_records = self.segment_into_records(structured_rows)
        print(f"  Segmented into {len(raw_records)} records")
        
        processed_records = []
        all_confidences = []
        
        for idx, raw_record in enumerate(raw_records):
            record = self.reconstruct_record_fields(
                raw_record, 
                image_name, 
                start_record_no + idx
            )
            
            corrected_record, confidences = self.validate_and_correct_record(record)
            
            processed_records.append(corrected_record)
            all_confidences.append({
                'record_no': start_record_no + idx,
                'user_id': corrected_record.get('UserID', ''),
                'field_confidences': confidences
            })
        
        self.debug_data['processed_records'] = processed_records
        self.debug_data['field_confidences'] = all_confidences
        
        return processed_records
    
    def generate_csv(self, records: List[Dict[str, str]], 
                     output_path: str = None) -> str:
        if not records:
            return ""
        
        rows = []
        for record in records:
            row = [record.get(field, '') for field in ALL_FIELD_NAMES]
            rows.append(row)
        
        csv_lines = [','.join(ALL_FIELD_NAMES)]
        for row in rows:
            escaped = []
            for value in row:
                value_str = str(value) if value else ''
                value_str = value_str.replace('"', '""')
                escaped.append(f'"{value_str}"')
            csv_lines.append(','.join(escaped))
        
        csv_content = '\n'.join(csv_lines)
        
        if output_path:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                f.write(csv_content)
            print(f"CSV saved to: {output_path}")
        
        return csv_content
    
    def generate_debug_json(self, output_path: str = None) -> str:
        debug_output = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_textract_blocks': len(self.debug_data['raw_textract_blocks']),
                'total_structured_rows': len(self.debug_data['structured_rows']),
                'total_raw_records': len(self.debug_data['raw_records']),
                'total_processed_records': len(self.debug_data['processed_records'])
            },
            'raw_textract_blocks': self.debug_data['raw_textract_blocks'][:50],
            'structured_rows': self.debug_data['structured_rows'],
            'raw_records': [
                {
                    'record_id': r.get('record_id'),
                    'all_text': r.get('all_text', '')[:500]
                }
                for r in self.debug_data['raw_records']
            ],
            'processed_records': self.debug_data['processed_records'],
            'field_confidences': self.debug_data['field_confidences']
        }
        
        json_content = json.dumps(debug_output, indent=2, default=str)
        
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(json_content)
            print(f"Debug JSON saved to: {output_path}")
        
        return json_content
    
    def run_pipeline(self, image_paths: List[str], 
                     output_dir: str = 'output') -> Dict[str, Any]:
        os.makedirs(output_dir, exist_ok=True)
        
        all_records = []
        total_start_no = 1
        
        for image_path in image_paths:
            try:
                records = self.process_image(
                    image_path, 
                    start_record_no=total_start_no
                )
                all_records.extend(records)
                total_start_no += len(records)
            except Exception as e:
                print(f"Error processing {image_path}: {e}")
                continue
        
        csv_path = os.path.join(output_dir, 'output.csv')
        self.generate_csv(all_records, csv_path)
        
        debug_path = os.path.join(output_dir, 'output_debug.json')
        self.generate_debug_json(debug_path)
        
        return {
            'total_records': len(all_records),
            'csv_path': csv_path,
            'debug_path': debug_path,
            'records': all_records
        }


def process_text_directly(raw_text: str, image_name: str = 'manual') -> List[Dict[str, str]]:
    pipeline = PharmaScanPipeline()
    
    blocks = []
    lines = raw_text.strip().split('\n')
    
    y_pos = 0.0
    for line in lines:
        if not line.strip():
            continue
        
        block = {
            'BlockType': 'LINE',
            'Text': line.strip(),
            'Confidence': 99.0,
            'Geometry': {
                'BoundingBox': {
                    'Left': 0.0,
                    'Top': y_pos,
                    'Width': 0.9,
                    'Height': 0.02
                }
            }
        }
        blocks.append(block)
        
        words = line.strip().split()
        x_pos = 0.0
        for word in words:
            word_block = {
                'BlockType': 'WORD',
                'Text': word,
                'Confidence': 99.0,
                'Geometry': {
                    'BoundingBox': {
                        'Left': x_pos,
                        'Top': y_pos,
                        'Width': len(word) * 0.01,
                        'Height': 0.02
                    }
                }
            }
            blocks.append(word_block)
            x_pos += len(word) * 0.01 + 0.01
        
        y_pos += 0.025
    
    response = {'Blocks': blocks}
    
    pipeline.debug_data['raw_textract_blocks'] = blocks
    
    structured_rows = pipeline.build_structured_table(response)
    raw_records = pipeline.segment_into_records(structured_rows)
    
    processed_records = []
    for idx, raw_record in enumerate(raw_records):
        record = pipeline.reconstruct_record_fields(raw_record, image_name, idx + 1)
        corrected_record, _ = pipeline.validate_and_correct_record(record)
        processed_records.append(corrected_record)
    
    return processed_records


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='PharmaScan Pipeline - Process pharmaceutical table images')
    parser.add_argument('images', nargs='*', help='Image file paths to process')
    parser.add_argument('--output', '-o', default='output', help='Output directory')
    parser.add_argument('--json', '-j', help='Process from Textract JSON file instead of image')
    parser.add_argument('--test', '-t', action='store_true', help='Run test with sample images')
    
    args = parser.parse_args()
    
    if args.test:
        test_images = [
            'attached_assets/1581_1765459045525.jpeg',
            'attached_assets/1582_1765459045525.jpeg'
        ]
        args.images = [img for img in test_images if os.path.exists(img)]
        if not args.images:
            print("No test images found in attached_assets/")
            return
    
    if args.json:
        pipeline = PharmaScanPipeline()
        records = pipeline.process_from_textract_json(args.json)
        os.makedirs(args.output, exist_ok=True)
        pipeline.generate_csv(records, os.path.join(args.output, 'output.csv'))
        pipeline.generate_debug_json(os.path.join(args.output, 'output_debug.json'))
        print(f"Processed {len(records)} records from JSON")
    elif args.images:
        pipeline = PharmaScanPipeline()
        result = pipeline.run_pipeline(args.images, args.output)
        print(f"\nPipeline complete!")
        print(f"  Total records: {result['total_records']}")
        print(f"  CSV output: {result['csv_path']}")
        print(f"  Debug output: {result['debug_path']}")
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
