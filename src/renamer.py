"""
Smart Auto-Rename System
Intelligently rename files based on content and patterns
"""

import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

from src.config import config
from src.logger import logger
from src.classifier import DocumentClassifier
from src.utils import sanitize_filename


class SmartRenamer:
    """Intelligently rename files based on content"""
    
    def __init__(self):
        self.rename_patterns = config.get_rename_patterns()
        self.classifier = DocumentClassifier()
    
    def extract_date_from_text(self, text: str) -> Optional[str]:
        """
        Extract date from text
        
        Args:
            text: Text to search
        
        Returns:
            Date string in YYYY-MM-DD format
        """
        # Common date patterns
        patterns = [
            r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})',  # YYYY-MM-DD or YYYY/MM/DD
            r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})',  # MM-DD-YYYY or DD-MM-YYYY
            r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})',  # Month DD, YYYY
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                
                # Try to parse date
                try:
                    if len(groups) == 3:
                        if groups[0].isalpha():
                            # Month name format
                            month_name = groups[0]
                            day = int(groups[1])
                            year = int(groups[2])
                            month = datetime.strptime(month_name, '%B').month
                            return f"{year:04d}-{month:02d}-{day:02d}"
                        elif len(groups[0]) == 4:
                            # YYYY-MM-DD format
                            year, month, day = int(groups[0]), int(groups[1]), int(groups[2])
                            return f"{year:04d}-{month:02d}-{day:02d}"
                        else:
                            # MM-DD-YYYY format (assuming US format)
                            month, day, year = int(groups[0]), int(groups[1]), int(groups[2])
                            return f"{year:04d}-{month:02d}-{day:02d}"
                except Exception as e:
                    logger.debug(f"Error parsing date: {e}")
                    continue
        
        return None
    
    def extract_company_name(self, text: str) -> Optional[str]:
        """
        Extract company name from text
        
        Args:
            text: Text to search
        
        Returns:
            Company name
        """
        # Common company patterns
        company_keywords = [
            'wells fargo', 'chase', 'bank of america', 'citibank', 'capital one',
            'amazon', 'google', 'microsoft', 'apple', 'netflix', 'spotify',
            'verizon', 'at&t', 't-mobile', 'comcast',
            'uber', 'lyft', 'doordash', 'grubhub',
            'walmart', 'target', 'costco', 'home depot'
        ]
        
        text_lower = text.lower()
        
        for company in company_keywords:
            if company in text_lower:
                # Return title case
                return company.title().replace(' ', '')
        
        # Try to find company name with Inc., LLC, Corp patterns
        patterns = [
            r'([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+(?:Inc|LLC|Corp|Corporation)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).replace(' ', '')
        
        return None
    
    def extract_invoice_number(self, text: str) -> Optional[str]:
        """Extract invoice number from text"""
        patterns = [
            r'invoice\s*#?\s*:?\s*(\d+)',
            r'inv\s*#?\s*:?\s*(\d+)',
            r'bill\s*#?\s*:?\s*(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def generate_bank_statement_name(self, file_path: Path, text: str) -> Optional[str]:
        """
        Generate filename for bank statement
        
        Args:
            file_path: Original file path
            text: Document text
        
        Returns:
            New filename
        """
        # Extract bank name
        bank = self.extract_company_name(text)
        if not bank:
            bank = "Unknown"
        
        # Extract date
        date_str = self.extract_date_from_text(text)
        if date_str:
            try:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                month = date_obj.strftime('%B')
                year = date_obj.year
            except:
                month = datetime.now().strftime('%B')
                year = datetime.now().year
        else:
            month = datetime.now().strftime('%B')
            year = datetime.now().year
        
        # Use pattern from config
        pattern = self.rename_patterns.get('bank_statement', 'BankStatement_{bank}_{month}_{year}.pdf')
        new_name = pattern.format(bank=bank, month=month, year=year)
        
        return sanitize_filename(new_name)
    
    def generate_invoice_name(self, file_path: Path, text: str) -> Optional[str]:
        """Generate filename for invoice"""
        # Extract company
        company = self.extract_company_name(text)
        if not company:
            company = "Vendor"
        
        # Extract date
        date_str = self.extract_date_from_text(text)
        if not date_str:
            date_str = datetime.now().strftime('%Y-%m-%d')
        
        # Extract invoice number
        invoice_num = self.extract_invoice_number(text)
        if invoice_num:
            new_name = f"Invoice_{company}_{date_str}_{invoice_num}{file_path.suffix}"
        else:
            new_name = f"Invoice_{company}_{date_str}{file_path.suffix}"
        
        return sanitize_filename(new_name)
    
    def generate_receipt_name(self, file_path: Path, text: str) -> Optional[str]:
        """Generate filename for receipt"""
        # Extract store name
        store = self.extract_company_name(text)
        if not store:
            store = "Store"
        
        # Extract date
        date_str = self.extract_date_from_text(text)
        if not date_str:
            date_str = datetime.now().strftime('%Y-%m-%d')
        
        new_name = f"Receipt_{store}_{date_str}{file_path.suffix}"
        
        return sanitize_filename(new_name)
    
    def generate_tax_document_name(self, file_path: Path, text: str) -> Optional[str]:
        """Generate filename for tax document"""
        # Try to find form type
        form_patterns = [
            r'form\s+(1040|w-2|w-4|1099)',
            r'(1040|w-2|w-4|1099)',
        ]
        
        form_type = None
        for pattern in form_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                form_type = match.group(1).upper()
                break
        
        if not form_type:
            form_type = "Tax"
        
        # Extract year
        year_match = re.search(r'\b(20\d{2})\b', text)
        year = year_match.group(1) if year_match else datetime.now().year
        
        new_name = f"Tax_{form_type}_{year}{file_path.suffix}"
        
        return sanitize_filename(new_name)
    
    def rename_document(self, file_path: Path, doc_type: Optional[str] = None) -> Optional[Path]:
        """
        Rename document based on content
        
        Args:
            file_path: Path to document
            doc_type: Document type (auto-detected if None)
        
        Returns:
            New file path, or None if renaming not needed
        """
        if not config.AUTO_RENAME:
            return None
        
        try:
            # Extract text from document
            text = self.classifier.extract_text(file_path)
            
            if not text:
                logger.debug(f"No text extracted from {file_path}, skipping rename")
                return None
            
            # Classify document if type not provided
            if not doc_type:
                classification = self.classifier.classify_document(file_path)
                if classification['classified']:
                    doc_type = classification['sub_category']
            
            # Generate new name based on type
            new_name = None
            
            if doc_type == 'Bank_Statements':
                new_name = self.generate_bank_statement_name(file_path, text)
            elif doc_type == 'Invoices':
                new_name = self.generate_invoice_name(file_path, text)
            elif doc_type == 'Receipts':
                new_name = self.generate_receipt_name(file_path, text)
            elif doc_type == 'Tax_Documents':
                new_name = self.generate_tax_document_name(file_path, text)
            
            if new_name and new_name != file_path.name:
                new_path = file_path.parent / new_name
                
                # Avoid overwriting existing files
                if new_path.exists():
                    counter = 1
                    stem = Path(new_name).stem
                    suffix = Path(new_name).suffix
                    while new_path.exists():
                        new_name = f"{stem}_{counter}{suffix}"
                        new_path = file_path.parent / new_name
                        counter += 1
                
                logger.info(f"Renaming: {file_path.name} -> {new_name}")
                return new_path
        
        except Exception as e:
            logger.error(f"Error renaming {file_path}: {e}")
        
        return None
    
    def rename_batch(self, file_paths: List[Path], dry_run: bool = True) -> Dict[str, Any]:
        """
        Rename multiple files
        
        Args:
            file_paths: List of file paths
            dry_run: If True, don't actually rename
        
        Returns:
            Rename statistics
        """
        stats = {
            'total': len(file_paths),
            'renamed': 0,
            'skipped': 0,
            'failed': 0,
            'renames': []
        }
        
        for file_path in file_paths:
            try:
                new_path = self.rename_document(file_path)
                
                if new_path:
                    if dry_run:
                        logger.info(f"[DRY RUN] Would rename: {file_path.name} -> {new_path.name}")
                    else:
                        file_path.rename(new_path)
                    
                    stats['renamed'] += 1
                    stats['renames'].append({
                        'original': str(file_path),
                        'new': str(new_path)
                    })
                else:
                    stats['skipped'] += 1
            
            except Exception as e:
                logger.error(f"Error renaming {file_path}: {e}")
                stats['failed'] += 1
        
        logger.info(f"Rename complete: {stats['renamed']} renamed, "
                   f"{stats['skipped']} skipped, {stats['failed']} failed")
        
        return stats

