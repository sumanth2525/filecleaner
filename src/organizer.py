"""
Core File Organizer Engine
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

from src.config import config
from src.logger import logger
from src.utils import (
    get_file_hash, get_file_info, safe_move, 
    create_directory_structure, delete_empty_folders,
    is_hidden_file
)


class FileOrganizer:
    """Main file organizer class"""
    
    def __init__(self, source_path: str, destination_path: str, dry_run: bool = False):
        """
        Initialize File Organizer
        
        Args:
            source_path: Source directory to organize
            destination_path: Destination directory for organized files
            dry_run: If True, simulate organization without moving files
        """
        self.source_path = Path(source_path)
        self.destination_path = Path(destination_path)
        self.dry_run = dry_run
        
        # Statistics
        self.stats = {
            'total_files': 0,
            'organized_files': 0,
            'skipped_files': 0,
            'failed_files': 0,
            'categories': defaultdict(int),
            'total_size': 0,
            'start_time': None,
            'end_time': None,
            'errors': []
        }
        
        # File registry
        self.file_registry: List[Dict[str, Any]] = []
        
        # Validate paths
        if not self.source_path.exists():
            raise FileNotFoundError(f"Source path does not exist: {source_path}")
        
        if not self.source_path.is_dir():
            raise NotADirectoryError(f"Source path is not a directory: {source_path}")
        
        logger.info(f"Initialized FileOrganizer: {source_path} -> {destination_path}")
    
    def scan_files(self) -> List[Path]:
        """
        Scan source directory for files
        
        Returns:
            List of file paths
        """
        logger.info(f"Scanning files in: {self.source_path}")
        files = []
        skip_folders = config.get_skip_folders()
        skip_files = config.get_skip_files()
        
        try:
            for root, dirs, filenames in os.walk(self.source_path):
                root_path = Path(root)
                
                # Filter out directories to skip
                dirs[:] = [d for d in dirs if d not in skip_folders and not d.startswith('.')]
                
                for filename in filenames:
                    # Skip files in skip list
                    if filename in skip_files:
                        continue
                    
                    file_path = root_path / filename
                    
                    # Skip hidden files (optional)
                    if is_hidden_file(file_path):
                        continue
                    
                    # Skip files that are too large
                    try:
                        size_mb = file_path.stat().st_size / (1024 * 1024)
                        if size_mb > config.MAX_FILE_SIZE_MB:
                            logger.warning(f"Skipping large file ({size_mb:.2f} MB): {file_path}")
                            self.stats['skipped_files'] += 1
                            continue
                    except Exception as e:
                        logger.error(f"Error checking file size: {file_path}: {e}")
                        continue
                    
                    files.append(file_path)
            
            self.stats['total_files'] = len(files)
            logger.info(f"Found {len(files)} files to process")
            return files
        
        except Exception as e:
            logger.error(f"Error scanning files: {e}")
            return []
    
    def categorize_file(self, file_path: Path) -> Tuple[str, Optional[str]]:
        """
        Determine category and subcategory for a file
        
        Args:
            file_path: Path to file
        
        Returns:
            Tuple of (category, subcategory)
        """
        extension = file_path.suffix.lower()
        filename = file_path.name.lower()
        
        # Get main category based on extension
        categories = config.get_categories()
        category = None
        subcategory = None
        
        for cat_name, cat_config in categories.items():
            extensions = cat_config.get('extensions', [])
            if extension in extensions:
                category = cat_config.get('folder', cat_name)
                
                # Check for subcategory
                subcategories = cat_config.get('subcategories', {})
                for subcat_name, subcat_patterns in subcategories.items():
                    # Check if any pattern matches
                    for pattern in subcat_patterns:
                        if isinstance(pattern, str):
                            if pattern in filename or pattern == extension:
                                subcategory = subcat_name
                                break
                    if subcategory:
                        break
                break
        
        # Default category if not found
        if not category:
            category = 'Others'
        
        return category, subcategory
    
    def get_destination_path(self, file_path: Path, category: str, subcategory: Optional[str] = None) -> Path:
        """
        Get destination path for a file
        
        Args:
            file_path: Source file path
            category: Category name
            subcategory: Subcategory name (optional)
        
        Returns:
            Destination path
        """
        # Build destination path
        if subcategory:
            dest_dir = self.destination_path / category / subcategory
        else:
            dest_dir = self.destination_path / category
        
        # Add date-based subfolder if configured
        processing_options = config.get_processing_options()
        if processing_options.get('create_dated_folders', False):
            date_format = processing_options.get('date_format', '%Y-%m-%d')
            date_str = datetime.now().strftime(date_format)
            dest_dir = dest_dir / date_str
        
        return dest_dir / file_path.name
    
    def organize_file(self, file_path: Path) -> bool:
        """
        Organize a single file
        
        Args:
            file_path: Path to file
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get category
            category, subcategory = self.categorize_file(file_path)
            
            # Get destination
            destination = self.get_destination_path(file_path, category, subcategory)
            
            # Move file
            success = safe_move(file_path, destination, dry_run=self.dry_run)
            
            if success:
                self.stats['organized_files'] += 1
                self.stats['categories'][category] += 1
                self.stats['total_size'] += file_path.stat().st_size
                
                # Add to registry
                file_info = get_file_info(file_path)
                file_info['category'] = category
                file_info['subcategory'] = subcategory
                file_info['destination'] = str(destination)
                self.file_registry.append(file_info)
                
                return True
            else:
                self.stats['failed_files'] += 1
                self.stats['errors'].append({
                    'file': str(file_path),
                    'error': 'Failed to move file'
                })
                return False
        
        except Exception as e:
            logger.error(f"Error organizing file {file_path}: {e}")
            self.stats['failed_files'] += 1
            self.stats['errors'].append({
                'file': str(file_path),
                'error': str(e)
            })
            return False
    
    def organize_all(self, parallel: bool = True) -> Dict[str, Any]:
        """
        Organize all files
        
        Args:
            parallel: If True, use parallel processing
        
        Returns:
            Statistics dictionary
        """
        self.stats['start_time'] = datetime.now()
        logger.info("Starting file organization...")
        
        # Create directory structure
        create_directory_structure(self.destination_path, config.get_categories())
        
        # Scan files
        files = self.scan_files()
        
        if not files:
            logger.warning("No files to organize")
            self.stats['end_time'] = datetime.now()
            return self.stats
        
        # Organize files
        if parallel and len(files) > 10:
            # Use parallel processing for better performance
            with ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as executor:
                futures = {executor.submit(self.organize_file, file): file for file in files}
                
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        file_path = futures[future]
                        logger.error(f"Error processing {file_path}: {e}")
        else:
            # Sequential processing
            for file_path in files:
                self.organize_file(file_path)
        
        # Clean up empty folders
        if config.DELETE_EMPTY_FOLDERS and not self.dry_run:
            deleted = delete_empty_folders(self.source_path, dry_run=self.dry_run)
            logger.info(f"Deleted {deleted} empty folders")
        
        self.stats['end_time'] = datetime.now()
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        logger.info(f"Organization complete in {duration:.2f} seconds")
        logger.info(f"Organized: {self.stats['organized_files']} files")
        logger.info(f"Skipped: {self.stats['skipped_files']} files")
        logger.info(f"Failed: {self.stats['failed_files']} files")
        
        return self.stats
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get organization statistics"""
        return self.stats
    
    def get_file_registry(self) -> List[Dict[str, Any]]:
        """Get file registry with all organized files"""
        return self.file_registry


class QuickOrganizer:
    """Quick organizer for simple tasks"""
    
    @staticmethod
    def organize_downloads(destination: Optional[str] = None, dry_run: bool = False) -> Dict[str, Any]:
        """
        Quick organize Downloads folder
        
        Args:
            destination: Destination path (default: Downloads/Organized)
            dry_run: Simulation mode
        
        Returns:
            Statistics
        """
        downloads = Path.home() / 'Downloads'
        if not destination:
            destination = str(downloads / 'Organized')
        
        organizer = FileOrganizer(str(downloads), destination, dry_run=dry_run)
        return organizer.organize_all()
    
    @staticmethod
    def organize_desktop(destination: Optional[str] = None, dry_run: bool = False) -> Dict[str, Any]:
        """
        Quick organize Desktop folder
        
        Args:
            destination: Destination path (default: Desktop/Organized)
            dry_run: Simulation mode
        
        Returns:
            Statistics
        """
        desktop = Path.home() / 'Desktop'
        if not destination:
            destination = str(desktop / 'Organized')
        
        organizer = FileOrganizer(str(desktop), destination, dry_run=dry_run)
        return organizer.organize_all()

