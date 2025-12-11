"""
Table builder for PharmaScan pipeline.
Reconstructs table structure from Textract blocks using geometric analysis.
"""
import re
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
from .utils import (
    extract_bounding_box, calculate_row_center, calculate_col_center,
    boxes_overlap_vertically, clean_text, merge_adjacent_words
)


class TextractBlock:
    def __init__(self, block: Dict[str, Any]):
        self.raw = block
        self.id = block.get('Id', '')
        self.block_type = block.get('BlockType', '')
        self.text = block.get('Text', '')
        self.confidence = block.get('Confidence', 0)
        self.bbox = extract_bounding_box(block)
        
        self.row_index = -1
        self.col_index = -1
        self.y_center = calculate_row_center(self.bbox) if self.bbox else 0
        self.x_center = calculate_col_center(self.bbox) if self.bbox else 0


class TableBuilder:
    
    def __init__(self, row_tolerance: float = 0.008, col_tolerance: float = 0.015):
        self.row_tolerance = row_tolerance
        self.col_tolerance = col_tolerance
        self.blocks: List[TextractBlock] = []
        self.rows: List[List[TextractBlock]] = []
        self.column_boundaries: List[float] = []
    
    def parse_textract_response(self, response: Dict[str, Any]) -> List[TextractBlock]:
        blocks = response.get('Blocks', [])
        parsed_blocks = []
        
        for block in blocks:
            block_type = block.get('BlockType', '')
            if block_type in ['LINE', 'WORD']:
                parsed_block = TextractBlock(block)
                if parsed_block.bbox and parsed_block.text:
                    parsed_blocks.append(parsed_block)
        
        parsed_blocks.sort(key=lambda b: (b.bbox['top'] if b.bbox else 0, b.bbox['left'] if b.bbox else 0))
        self.blocks = parsed_blocks
        return parsed_blocks
    
    def cluster_into_rows(self, blocks: List[TextractBlock]) -> List[List[TextractBlock]]:
        if not blocks:
            return []
        
        valid_blocks = [b for b in blocks if b.bbox is not None]
        if not valid_blocks:
            return []
        
        sorted_blocks = sorted(valid_blocks, key=lambda b: b.bbox['top'])
        
        rows = []
        current_row = [sorted_blocks[0]]
        current_row_top = sorted_blocks[0].bbox['top']
        current_row_bottom = sorted_blocks[0].bbox['bottom']
        
        for block in sorted_blocks[1:]:
            if block.bbox is None:
                continue
            block_center = block.y_center
            row_center = (current_row_top + current_row_bottom) / 2
            
            if abs(block_center - row_center) <= self.row_tolerance or \
               boxes_overlap_vertically(
                   {'top': current_row_top, 'bottom': current_row_bottom, 'height': current_row_bottom - current_row_top},
                   block.bbox,
                   tolerance=self.row_tolerance
               ):
                current_row.append(block)
                current_row_bottom = max(current_row_bottom, block.bbox['bottom'])
            else:
                current_row.sort(key=lambda b: b.bbox['left'] if b.bbox else 0)
                rows.append(current_row)
                current_row = [block]
                current_row_top = block.bbox['top']
                current_row_bottom = block.bbox['bottom']
        
        if current_row:
            current_row.sort(key=lambda b: b.bbox['left'] if b.bbox else 0)
            rows.append(current_row)
        
        self.rows = rows
        return rows
    
    def detect_column_boundaries(self, rows: List[List[TextractBlock]], 
                                  expected_cols: int = 0) -> List[float]:
        if not rows:
            return []
        
        all_x_positions = []
        for row in rows:
            for block in row:
                if block.bbox:
                    all_x_positions.append(block.bbox['left'])
                    all_x_positions.append(block.bbox['right'])
        
        all_x_positions.sort()
        
        boundaries = []
        if all_x_positions:
            boundaries.append(0.0)
            
            prev_x = all_x_positions[0]
            gaps = []
            
            for x in all_x_positions[1:]:
                if x - prev_x > self.col_tolerance:
                    gaps.append((prev_x, x, x - prev_x))
                prev_x = x
            
            gaps.sort(key=lambda g: g[2], reverse=True)
            
            num_boundaries = expected_cols - 1 if expected_cols > 0 else min(20, len(gaps))
            for gap in gaps[:num_boundaries]:
                mid = (gap[0] + gap[1]) / 2
                boundaries.append(mid)
            
            boundaries.append(1.0)
        
        boundaries.sort()
        self.column_boundaries = boundaries
        return boundaries
    
    def assign_columns(self, rows: List[List[TextractBlock]], 
                       boundaries: List[float]) -> List[List[TextractBlock]]:
        if not boundaries or len(boundaries) < 2:
            return rows
        
        for row in rows:
            for block in row:
                if block.bbox is None:
                    continue
                block_center = block.x_center
                
                for i in range(len(boundaries) - 1):
                    if boundaries[i] <= block_center < boundaries[i + 1]:
                        block.col_index = i
                        break
                else:
                    block.col_index = len(boundaries) - 2
        
        return rows
    
    def merge_row_text(self, row: List[TextractBlock]) -> str:
        valid_row = [b for b in row if b.bbox is not None]
        sorted_row = sorted(valid_row, key=lambda b: b.bbox['left'])
        return ' '.join(block.text for block in sorted_row)
    
    def build_structured_rows(self, rows: List[List[TextractBlock]]) -> List[Dict[str, Any]]:
        structured = []
        
        for row_idx, row in enumerate(rows):
            valid_blocks = [b for b in row if b.bbox is not None]
            if not valid_blocks:
                continue
            
            row_data = {
                'row_index': row_idx,
                'text': self.merge_row_text(row),
                'blocks': [],
                'bbox': {
                    'top': min(b.bbox['top'] for b in valid_blocks),
                    'bottom': max(b.bbox['bottom'] for b in valid_blocks),
                    'left': min(b.bbox['left'] for b in valid_blocks),
                    'right': max(b.bbox['right'] for b in valid_blocks),
                }
            }
            
            for block in sorted(valid_blocks, key=lambda b: b.bbox['left']):
                row_data['blocks'].append({
                    'text': block.text,
                    'confidence': block.confidence,
                    'col_index': block.col_index,
                    'bbox': block.bbox
                })
            
            structured.append(row_data)
        
        return structured
    
    def process(self, textract_response: Dict[str, Any]) -> List[Dict[str, Any]]:
        blocks = self.parse_textract_response(textract_response)
        
        word_blocks = [b for b in blocks if b.block_type == 'WORD']
        line_blocks = [b for b in blocks if b.block_type == 'LINE']
        
        target_blocks = word_blocks if word_blocks else line_blocks
        
        rows = self.cluster_into_rows(target_blocks)
        
        boundaries = self.detect_column_boundaries(rows)
        
        rows = self.assign_columns(rows, boundaries)
        
        structured_rows = self.build_structured_rows(rows)
        
        return structured_rows


class RecordBuilder:
    
    def __init__(self):
        self.record_pattern = re.compile(r'^\d{5}\s+')
        self.email_pattern = re.compile(r'[\w.-]+@[\w.-]+\.\w+', re.IGNORECASE)
    
    def is_record_start(self, row_text: str) -> bool:
        text = row_text.strip()
        
        first_word = text.split()[0] if text.split() else ''
        if not re.match(r'^\d{5}$', first_word):
            return False
        
        if self.email_pattern.search(text):
            return True
        
        return False
    
    def extract_record_id(self, row_text: str) -> Optional[str]:
        match = re.match(r'^(\d{5})\s+', row_text.strip())
        if match:
            return match.group(1)
        
        words = row_text.split()
        if words and re.match(r'^\d{5}$', words[0]):
            return words[0]
        
        return None
    
    def segment_records(self, structured_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        records = []
        current_record = None
        
        for row in structured_rows:
            row_text = row['text']
            
            if self.is_record_start(row_text):
                if current_record is not None:
                    records.append(current_record)
                
                record_id = self.extract_record_id(row_text)
                current_record = {
                    'record_id': record_id,
                    'rows': [row],
                    'all_text': row_text,
                    'blocks': row['blocks']
                }
            elif current_record is not None:
                current_record['rows'].append(row)
                current_record['all_text'] += ' ' + row_text
                current_record['blocks'].extend(row['blocks'])
        
        if current_record is not None:
            records.append(current_record)
        
        return records
