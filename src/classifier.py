"""
Smart Document Classifier
Uses keywords and patterns to classify documents into specific types
"""

import re
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import PyPDF2
import docx
from src.config import config
from src.logger import logger


class DocumentClassifier:
    """Classify documents based on content analysis"""
    
    def __init__(self):
        self.document_types = config.get_document_types()
        self._text_cache: Dict[str, str] = {}
    
    def extract_text_from_pdf(self, file_path: Path, max_pages: int = 5) -> str:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
            max_pages: Maximum pages to extract (for performance)
        
        Returns:
            Extracted text
        """
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = min(len(pdf_reader.pages), max_pages)
                
                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() or ""
        
        except Exception as e:
            logger.error(f"Error extracting text from PDF {file_path}: {e}")
        
        return text.lower()
    
    def extract_text_from_docx(self, file_path: Path) -> str:
        """
        Extract text from DOCX file
        
        Args:
            file_path: Path to DOCX file
        
        Returns:
            Extracted text
        """
        text = ""
        try:
            doc = docx.Document(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        
        except Exception as e:
            logger.error(f"Error extracting text from DOCX {file_path}: {e}")
        
        return text.lower()
    
    def extract_text_from_txt(self, file_path: Path, max_chars: int = 10000) -> str:
        """
        Extract text from TXT file
        
        Args:
            file_path: Path to TXT file
            max_chars: Maximum characters to read
        
        Returns:
            Extracted text
        """
        text = ""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                text = file.read(max_chars)
        
        except Exception as e:
            logger.error(f"Error extracting text from TXT {file_path}: {e}")
        
        return text.lower()
    
    def extract_text(self, file_path: Path) -> str:
        """
        Extract text from file based on extension
        
        Args:
            file_path: Path to file
        
        Returns:
            Extracted text
        """
        # Check cache
        cache_key = str(file_path)
        if cache_key in self._text_cache:
            return self._text_cache[cache_key]
        
        extension = file_path.suffix.lower()
        text = ""
        
        if extension == '.pdf':
            text = self.extract_text_from_pdf(file_path)
        elif extension in ['.docx', '.doc']:
            text = self.extract_text_from_docx(file_path)
        elif extension in ['.txt', '.md', '.rtf']:
            text = self.extract_text_from_txt(file_path)
        
        # Cache result
        self._text_cache[cache_key] = text
        
        return text
    
    def classify_by_keywords(self, text: str) -> Tuple[Optional[str], Optional[str], float]:
        """
        Classify document by keyword matching
        
        Args:
            text: Document text
        
        Returns:
            Tuple of (main_category, sub_category, confidence)
        """
        best_match = None
        best_subcategory = None
        best_score = 0.0
        
        for main_category, subcategories in self.document_types.items():
            for subcategory, config_dict in subcategories.items():
                keywords = config_dict.get('keywords', [])
                
                # Count keyword matches
                matches = 0
                for keyword in keywords:
                    # Use word boundaries for better matching
                    pattern = r'\b' + re.escape(keyword) + r'\b'
                    if re.search(pattern, text, re.IGNORECASE):
                        matches += 1
                
                # Calculate confidence score
                if keywords:
                    score = matches / len(keywords)
                    
                    if score > best_score:
                        best_score = score
                        best_match = main_category
                        best_subcategory = subcategory
        
        # Return None if confidence is too low
        if best_score < 0.2:  # Minimum 20% confidence
            return None, None, 0.0
        
        return best_match, best_subcategory, best_score
    
    def classify_document(self, file_path: Path) -> Dict[str, Any]:
        """
        Classify a document file
        
        Args:
            file_path: Path to document
        
        Returns:
            Classification result dictionary
        """
        result = {
            'file': str(file_path),
            'main_category': None,
            'sub_category': None,
            'confidence': 0.0,
            'folder': None,
            'classified': False
        }
        
        try:
            # Extract text
            text = self.extract_text(file_path)
            
            if not text:
                logger.debug(f"No text extracted from {file_path}")
                return result
            
            # Classify by keywords
            main_cat, sub_cat, confidence = self.classify_by_keywords(text)
            
            if main_cat and sub_cat:
                result['main_category'] = main_cat
                result['sub_category'] = sub_cat
                result['confidence'] = confidence
                result['classified'] = True
                
                # Get folder path from config
                doc_config = self.document_types.get(main_cat, {}).get(sub_cat, {})
                result['folder'] = doc_config.get('folder', f"{main_cat}/{sub_cat}")
                
                logger.info(f"Classified {file_path.name}: {main_cat}/{sub_cat} (confidence: {confidence:.2f})")
        
        except Exception as e:
            logger.error(f"Error classifying document {file_path}: {e}")
        
        return result
    
    def classify_batch(self, file_paths: List[Path]) -> List[Dict[str, Any]]:
        """
        Classify multiple documents
        
        Args:
            file_paths: List of file paths
        
        Returns:
            List of classification results
        """
        results = []
        for file_path in file_paths:
            result = self.classify_document(file_path)
            results.append(result)
        
        return results
    
    def get_supported_extensions(self) -> List[str]:
        """Get list of supported file extensions"""
        return ['.pdf', '.doc', '.docx', '.txt', '.md', '.rtf']


class SmartOrganizer:
    """Organizer that uses document classification"""
    
    def __init__(self, source_path: str, destination_path: str, dry_run: bool = False):
        self.source_path = Path(source_path)
        self.destination_path = Path(destination_path)
        self.dry_run = dry_run
        self.classifier = DocumentClassifier()
    
    def organize_documents(self) -> Dict[str, Any]:
        """
        Organize documents with smart classification
        
        Returns:
            Statistics dictionary
        """
        from src.organizer import FileOrganizer
        from src.utils import safe_move
        
        stats = {
            'total_docs': 0,
            'classified_docs': 0,
            'unclassified_docs': 0,
            'classifications': {}
        }
        
        # Get all document files
        supported_exts = self.classifier.get_supported_extensions()
        doc_files = []
        
        for ext in supported_exts:
            doc_files.extend(self.source_path.glob(f"**/*{ext}"))
        
        stats['total_docs'] = len(doc_files)
        logger.info(f"Found {len(doc_files)} documents to classify")
        
        # Classify and organize
        for file_path in doc_files:
            classification = self.classifier.classify_document(file_path)
            
            if classification['classified']:
                # Move to classified folder
                dest_folder = self.destination_path / classification['folder']
                dest_path = dest_folder / file_path.name
                
                success = safe_move(file_path, dest_path, dry_run=self.dry_run)
                
                if success:
                    stats['classified_docs'] += 1
                    category_key = f"{classification['main_category']}/{classification['sub_category']}"
                    stats['classifications'][category_key] = stats['classifications'].get(category_key, 0) + 1
            else:
                stats['unclassified_docs'] += 1
        
        logger.info(f"Classification complete: {stats['classified_docs']} classified, {stats['unclassified_docs']} unclassified")
        
        return stats

