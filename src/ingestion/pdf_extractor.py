"""PDF extraction using PyMuPDF with layout awareness and quality gates."""

import fitz  # PyMuPDF
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class ExtractedPage:
    """Represents a single extracted page with metadata."""
    page_number: int
    text: str
    section: Optional[str] = None
    text_length: int = 0
    is_valid: bool = True
    quality_issues: List[str] = None

    def __post_init__(self):
        if self.quality_issues is None:
            self.quality_issues = []
        if self.text:
            self.text_length = len(self.text)


class PDFExtractor:
    """Extract text from PDFs using PyMuPDF with quality gates."""
    
    def __init__(
        self,
        min_text_length: int = 100,
        min_text_density: float = 0.5,
        extract_sections: bool = True
    ):
        """
        Initialize PDF extractor.
        
        Args:
            min_text_length: Minimum characters per page to consider valid
            min_text_density: Minimum text density (chars/total_chars) to flag as valid
            extract_sections: Whether to attempt section heading extraction
        """
        self.min_text_length = min_text_length
        self.min_text_density = min_text_density
        self.extract_sections = extract_sections
    
    def extract(self, pdf_path: str) -> List[ExtractedPage]:
        """
        Extract text from PDF with quality gates.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            List of ExtractedPage objects with metadata
        """
        doc = fitz.open(pdf_path)
        pages = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            # Extract text blocks with position metadata
            text_blocks = page.get_text("blocks")
            
            # Combine text blocks
            full_text = ""
            for block in text_blocks:
                if len(block) >= 4:  # Block format: (x0, y0, x1, y1, text, ...)
                    text = block[4] if len(block) > 4 else ""
                    if text.strip():
                        full_text += text + "\n"
            
            # Clean text
            full_text = full_text.strip()
            
            # Extract section heading if possible (look for common patterns)
            section = self._extract_section_heading(page, full_text) if self.extract_sections else None
            
            # Quality gates
            is_valid, quality_issues = self._check_quality(page, full_text)
            
            extracted_page = ExtractedPage(
                page_number=page_num + 1,  # 1-indexed
                text=full_text,
                section=section,
                is_valid=is_valid,
                quality_issues=quality_issues
            )
            
            pages.append(extracted_page)
        
        doc.close()
        return pages
    
    def _extract_section_heading(self, page, text: str) -> Optional[str]:
        """Extract section heading with improved heuristics."""
        import re
        
        lines = text.split('\n')[:20]  # Check first 20 lines
        
        # Common academic paper sections (ordered by importance)
        COMMON_SECTIONS = [
            'Abstract', 'Introduction', 'Background', 'Related Work',
            'Method', 'Methods', 'Methodology', 'Approach', 'Model', 
            'Architecture', 'Experimental Setup', 'Experiments',
            'Results', 'Evaluation', 'Discussion', 'Analysis',
            'Conclusion', 'Future Work', 'Limitations',
            'Acknowledgments', 'References', 'Appendix'
        ]
        
        for line in lines:
            line = line.strip()
            if not line or len(line) > 100:
                continue
                
            # Check for exact or partial matches with common sections
            for section in COMMON_SECTIONS:
                if section.lower() in line.lower() and len(line) < 50:
                    return section  # Return canonical name
            
            # Check for numbered sections (1. Introduction, 2.1 Method)
            if re.match(r'^\d+\.?\d*\s+[A-Z]', line):
                # Extract section name after number
                section_name = re.sub(r'^\d+\.?\d*\s+', '', line)
                return section_name[:30]  # Truncate if too long
        
        return "Body"  # Default instead of None
    
    def _check_quality(self, page, text: str) -> tuple[bool, List[str]]:
        """
        Check page quality and return (is_valid, issues).
        
        Args:
            page: PyMuPDF page object
            text: Extracted text
            
        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []
        text_length = len(text)
        
        # Check minimum text length
        if text_length < self.min_text_length:
            issues.append(f"Text too short: {text_length} chars (min: {self.min_text_length})")
        
        # Check text density (rough estimate)
        # Get page dimensions
        rect = page.rect
        page_area = rect.width * rect.height
        if page_area > 0:
            # Rough estimate: assume average char is ~10x10 pixels
            estimated_chars_per_area = text_length / (page_area / 100) if page_area > 0 else 0
            density = min(estimated_chars_per_area, 1.0)  # Cap at 1.0
            
            if density < self.min_text_density:
                issues.append(f"Low text density: {density:.2f} (min: {self.min_text_density})")
        
        # Check for garbage patterns
        if text_length > 0:
            # High ratio of special chars might indicate garbage
            special_char_ratio = sum(1 for c in text if not c.isalnum() and not c.isspace()) / text_length
            if special_char_ratio > 0.5:
                issues.append(f"High special character ratio: {special_char_ratio:.2f}")
        
        is_valid = len(issues) == 0 or text_length >= self.min_text_length
        
        return is_valid, issues
    
    def extract_with_metadata(self, pdf_path: str) -> Dict:
        """
        Extract PDF with full metadata structure.
        
        Returns:
            Dict with 'pages', 'total_pages', 'valid_pages', 'paper_id' (filename)
        """
        import os
        paper_id = os.path.splitext(os.path.basename(pdf_path))[0]
        
        pages = self.extract(pdf_path)
        valid_pages = [p for p in pages if p.is_valid]
        
        return {
            'paper_id': paper_id,
            'pdf_path': pdf_path,
            'total_pages': len(pages),
            'valid_pages': len(valid_pages),
            'pages': pages
        }

