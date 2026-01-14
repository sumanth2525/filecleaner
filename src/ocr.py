"""
OCR and Text Extraction
Extract text from images and scanned documents
"""

from pathlib import Path
from typing import Dict, Any, Optional
import pytesseract
from PIL import Image
import pdfplumber

from src.config import config
from src.logger import logger


class OCRProcessor:
    """Perform OCR on images and PDFs"""
    
    def __init__(self):
        # Set Tesseract path if configured
        if config.TESSERACT_PATH:
            pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_PATH
        
        self.languages = config.OCR_LANGUAGES
    
    def extract_text_from_image(self, image_path: Path) -> str:
        """
        Extract text from image using OCR
        
        Args:
            image_path: Path to image file
        
        Returns:
            Extracted text
        """
        try:
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                
                # Perform OCR
                text = pytesseract.image_to_string(
                    img, 
                    lang=self.languages,
                    config='--psm 3'  # Fully automatic page segmentation
                )
                
                return text.strip()
        
        except Exception as e:
            logger.error(f"Error performing OCR on {image_path}: {e}")
            return ""
    
    def extract_text_from_pdf(self, pdf_path: Path, max_pages: int = 10) -> str:
        """
        Extract text from PDF (including OCR if needed)
        
        Args:
            pdf_path: Path to PDF file
            max_pages: Maximum pages to process
        
        Returns:
            Extracted text
        """
        text = ""
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                num_pages = min(len(pdf.pages), max_pages)
                
                for page_num in range(num_pages):
                    page = pdf.pages[page_num]
                    page_text = page.extract_text()
                    
                    if page_text:
                        text += page_text + "\n"
                    else:
                        # Try OCR if no text found
                        try:
                            img = page.to_image(resolution=300)
                            pil_img = img.original
                            ocr_text = pytesseract.image_to_string(pil_img, lang=self.languages)
                            text += ocr_text + "\n"
                        except Exception as e:
                            logger.debug(f"OCR failed for page {page_num} in {pdf_path}: {e}")
        
        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {e}")
        
        return text.strip()
    
    def process_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Process file and extract text
        
        Args:
            file_path: Path to file
        
        Returns:
            Processing results
        """
        result = {
            'file': str(file_path),
            'text': '',
            'success': False,
            'method': None
        }
        
        extension = file_path.suffix.lower()
        
        try:
            if extension in ['.jpg', '.jpeg', '.png', '.tiff', '.bmp', '.gif']:
                result['text'] = self.extract_text_from_image(file_path)
                result['method'] = 'OCR'
                result['success'] = bool(result['text'])
            
            elif extension == '.pdf':
                result['text'] = self.extract_text_from_pdf(file_path)
                result['method'] = 'PDF_Extract_OCR'
                result['success'] = bool(result['text'])
            
            else:
                logger.warning(f"Unsupported file type for OCR: {extension}")
        
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
        
        return result
    
    def is_available(self) -> bool:
        """Check if OCR is available"""
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            logger.warning("Tesseract OCR not available")
            return False

