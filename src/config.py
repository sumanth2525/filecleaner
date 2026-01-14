"""
Configuration management for File Organizer Agent
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Main configuration class"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self.load_config()
        self.load_env_vars()
    
    def load_config(self) -> None:
        """Load configuration from YAML file"""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
        else:
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
    
    def load_env_vars(self) -> None:
        """Load configuration from environment variables"""
        self.APP_NAME = os.getenv('APP_NAME', 'FileOrganizerAgent')
        self.APP_VERSION = os.getenv('APP_VERSION', '1.0.0')
        self.DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
        
        # Paths
        self.DEFAULT_SCAN_PATH = os.getenv('DEFAULT_SCAN_PATH', '')
        self.ORGANIZED_PATH = os.getenv('ORGANIZED_PATH', '')
        self.QUARANTINE_PATH = Path(os.getenv('QUARANTINE_PATH', './quarantine'))
        self.LOGS_PATH = Path(os.getenv('LOGS_PATH', './logs'))
        self.REPORTS_PATH = Path(os.getenv('REPORTS_PATH', './reports'))
        
        # Web UI
        self.WEB_HOST = os.getenv('WEB_HOST', '0.0.0.0')
        self.WEB_PORT = int(os.getenv('WEB_PORT', '8000'))
        self.SECRET_KEY = os.getenv('SECRET_KEY', 'change-this-secret-key')
        
        # Processing
        self.DRY_RUN = os.getenv('DRY_RUN', 'False').lower() == 'true'
        self.CREATE_BACKUP = os.getenv('CREATE_BACKUP', 'True').lower() == 'true'
        self.DETECT_DUPLICATES = os.getenv('DETECT_DUPLICATES', 'True').lower() == 'true'
        self.SCAN_FOR_PII = os.getenv('SCAN_FOR_PII', 'True').lower() == 'true'
        self.EXTRACT_METADATA = os.getenv('EXTRACT_METADATA', 'True').lower() == 'true'
        self.USE_OCR = os.getenv('USE_OCR', 'False').lower() == 'true'
        
        # PII Detection
        self.PII_DETECT_SSN = os.getenv('PII_DETECT_SSN', 'True').lower() == 'true'
        self.PII_DETECT_PHONE = os.getenv('PII_DETECT_PHONE', 'True').lower() == 'true'
        self.PII_DETECT_EMAIL = os.getenv('PII_DETECT_EMAIL', 'True').lower() == 'true'
        self.PII_DETECT_CREDIT_CARD = os.getenv('PII_DETECT_CREDIT_CARD', 'True').lower() == 'true'
        self.PII_DETECT_BANK_ACCOUNT = os.getenv('PII_DETECT_BANK_ACCOUNT', 'True').lower() == 'true'
        
        # Performance
        self.MAX_WORKERS = int(os.getenv('MAX_WORKERS', '4'))
        self.MAX_FILE_SIZE_MB = int(os.getenv('MAX_FILE_SIZE_MB', '100'))
        self.CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', '8192'))
        
        # OCR
        self.TESSERACT_PATH = os.getenv('TESSERACT_PATH', '')
        self.OCR_LANGUAGES = os.getenv('OCR_LANGUAGES', 'eng')
        
        # Advanced
        self.AUTO_RENAME = os.getenv('AUTO_RENAME', 'False').lower() == 'true'
        self.COMPRESS_OLD_FILES = os.getenv('COMPRESS_OLD_FILES', 'False').lower() == 'true'
        self.DAYS_TO_COMPRESS = int(os.getenv('DAYS_TO_COMPRESS', '90'))
        self.DELETE_EMPTY_FOLDERS = os.getenv('DELETE_EMPTY_FOLDERS', 'True').lower() == 'true'
        
        # Create directories
        self.QUARANTINE_PATH.mkdir(parents=True, exist_ok=True)
        self.LOGS_PATH.mkdir(parents=True, exist_ok=True)
        self.REPORTS_PATH.mkdir(parents=True, exist_ok=True)
    
    def get_categories(self) -> Dict[str, Any]:
        """Get file categories configuration"""
        return self._config.get('categories', {})
    
    def get_document_types(self) -> Dict[str, Any]:
        """Get document classification types"""
        return self._config.get('document_types', {})
    
    def get_pii_patterns(self) -> Dict[str, Any]:
        """Get PII detection patterns"""
        return self._config.get('pii_patterns', {})
    
    def get_security_rules(self) -> Dict[str, Any]:
        """Get security rules"""
        return self._config.get('security', {})
    
    def get_rename_patterns(self) -> Dict[str, Any]:
        """Get auto-rename patterns"""
        return self._config.get('rename_patterns', {})
    
    def get_duplicate_config(self) -> Dict[str, Any]:
        """Get duplicate detection configuration"""
        return self._config.get('duplicate_detection', {})
    
    def get_processing_options(self) -> Dict[str, Any]:
        """Get processing options"""
        return self._config.get('processing', {})
    
    def get_extension_category(self, extension: str) -> str:
        """Get category for file extension"""
        extension = extension.lower()
        categories = self.get_categories()
        
        for category, config in categories.items():
            if extension in config.get('extensions', []):
                return category
        
        return 'Others'
    
    def get_skip_folders(self) -> List[str]:
        """Get list of folders to skip"""
        return self.get_processing_options().get('skip_folders', [])
    
    def get_skip_files(self) -> List[str]:
        """Get list of files to skip"""
        return self.get_processing_options().get('skip_files', [])


# Global config instance
config = Config()

