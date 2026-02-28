import os
import re
from pypdf import PdfReader
from docx import Document as DocxDocument
import pytesseract
from PIL import Image
import io


class DocumentProcessor:
    """Service for processing legal documents"""
    
    @staticmethod
    def extract_text_from_pdf(file_path):
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
        
        Returns:
            dict with extracted_text, page_count, is_scanned
        """
        try:
            reader = PdfReader(file_path)
            page_count = len(reader.pages)
            
            text_parts = []
            total_chars = 0
            
            for page_num, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(f"--- Page {page_num} ---\n{page_text}")
                    total_chars += len(page_text.strip())
            
            full_text = "\n\n".join(text_parts)
            
            # Check if document is scanned (very little text extracted)
            avg_chars_per_page = total_chars / page_count if page_count > 0 else 0
            is_scanned = avg_chars_per_page < 100
            
            return {
                'extracted_text': full_text,
                'page_count': page_count,
                'is_scanned': is_scanned,
                'success': True
            }
        
        except Exception as e:
            print(f"PDF extraction error: {str(e)}")
            return {
                'extracted_text': None,
                'page_count': 0,
                'is_scanned': False,
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def extract_text_from_docx(file_path):
        """
        Extract text from DOCX file
        
        Args:
            file_path: Path to DOCX file
        
        Returns:
            dict with extracted_text, page_count (estimated)
        """
        try:
            doc = DocxDocument(file_path)
            
            text_parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            full_text = "\n\n".join(text_parts)
            
            # Estimate page count (rough: 450 words per page)
            word_count = len(full_text.split())
            estimated_pages = max(1, word_count // 450)
            
            return {
                'extracted_text': full_text,
                'page_count': estimated_pages,
                'is_scanned': False,
                'success': True
            }
        
        except Exception as e:
            print(f"DOCX extraction error: {str(e)}")
            return {
                'extracted_text': None,
                'page_count': 0,
                'is_scanned': False,
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def perform_ocr(file_path):
        """
        Perform OCR on scanned PDF
        
        Args:
            file_path: Path to PDF file
        
        Returns:
            Extracted text or None
        """
        try:
            # This is a placeholder - full OCR implementation would be more complex
            # Would need to convert PDF pages to images and run pytesseract on each
            print("OCR not fully implemented yet")
            return None
        except Exception as e:
            print(f"OCR error: {str(e)}")
            return None
    
    @staticmethod
    def detect_language(text):
        """
        Detect language of text
        
        Args:
            text: Text to analyze
        
        Returns:
            Language code (default: 'en')
        """
        try:
            from langdetect import detect
            if text and len(text) > 50:
                return detect(text)
        except Exception as e:
            print(f"Language detection error: {str(e)}")
        
        return 'en'
    
    @staticmethod
    def extract_document_structure(text):
        """
        Extract document structure (sections, headers)
        
        Args:
            text: Document text
        
        Returns:
            List of sections found
        """
        sections = []
        
        # Common legal document section patterns
        patterns = [
            r'^(ARTICLE|Article)\s+([IVXLCDM]+|[\d]+)[\.:]\s*(.+)$',
            r'^(SECTION|Section)\s+(\d+[\.\d]*)[\.:]\s*(.+)$',
            r'^\d+\.\s+([A-Z][A-Za-z\s]+)$',
            r'^([A-Z][A-Z\s]{3,}):?\s*$'
        ]
        
        lines = text.split('\n')
        for i, line in enumerate(lines):
            line = line.strip()
            for pattern in patterns:
                match = re.match(pattern, line)
                if match:
                    sections.append({
                        'line_num': i,
                        'text': line,
                        'type': 'section_header'
                    })
                    break
        
        return sections
    
    @staticmethod
    def count_pages(file_path, file_type):
        """
        Count pages in document
        
        Args:
            file_path: Path to file
            file_type: File extension (pdf, docx)
        
        Returns:
            Page count
        """
        if file_type == 'pdf':
            result = DocumentProcessor.extract_text_from_pdf(file_path)
            return result.get('page_count', 0)
        elif file_type == 'docx':
            result = DocumentProcessor.extract_text_from_docx(file_path)
            return result.get('page_count', 0)
        
        return 0
    
    @staticmethod
    def validate_file(filename, file_size, max_size_mb=50):
        """
        Validate file before processing
        
        Args:
            filename: Original filename
            file_size: File size in bytes
            max_size_mb: Maximum allowed size in MB
        
        Returns:
            (is_valid, error_message)
        """
        # Check extension
        if not '.' in filename:
            return False, "Invalid file format"
        
        ext = filename.rsplit('.', 1)[1].lower()
        if ext not in ['pdf', 'docx']:
            return False, f"Unsupported file type: {ext}"
        
        # Check size
        max_bytes = max_size_mb * 1024 * 1024
        if file_size > max_bytes:
            return False, f"File too large. Maximum size is {max_size_mb}MB"
        
        if file_size == 0:
            return False, "File is empty"
        
        return True, None
