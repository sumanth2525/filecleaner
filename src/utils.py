"""
Utility functions for File Organizer Agent
"""

import hashlib
import os
import re
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
import humanize
from src.logger import logger


def get_file_hash(file_path: Path, algorithm: str = 'md5', chunk_size: int = 8192) -> str:
    """
    Calculate hash of a file
    
    Args:
        file_path: Path to file
        algorithm: Hash algorithm (md5, sha1, sha256)
        chunk_size: Size of chunks to read
    
    Returns:
        Hash string
    """
    try:
        hash_obj = hashlib.new(algorithm)
        with open(file_path, 'rb') as f:
            while chunk := f.read(chunk_size):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()
    except Exception as e:
        logger.error(f"Error calculating hash for {file_path}: {e}")
        return ""


def get_file_size_formatted(size_bytes: int) -> str:
    """Format file size in human-readable format"""
    return humanize.naturalsize(size_bytes, binary=True)


def get_creation_date(file_path: Path) -> datetime:
    """Get file creation date"""
    try:
        stat = file_path.stat()
        # Use creation time on Windows, modification time on Unix
        timestamp = stat.st_ctime if os.name == 'nt' else stat.st_mtime
        return datetime.fromtimestamp(timestamp)
    except Exception as e:
        logger.error(f"Error getting creation date for {file_path}: {e}")
        return datetime.now()


def get_modification_date(file_path: Path) -> datetime:
    """Get file modification date"""
    try:
        return datetime.fromtimestamp(file_path.stat().st_mtime)
    except Exception as e:
        logger.error(f"Error getting modification date for {file_path}: {e}")
        return datetime.now()


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters
    
    Args:
        filename: Original filename
    
    Returns:
        Sanitized filename
    """
    # Remove invalid characters for Windows and Unix
    invalid_chars = r'[<>:"/\\|?*]'
    sanitized = re.sub(invalid_chars, '_', filename)
    
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')
    
    # Limit length
    max_length = 200
    if len(sanitized) > max_length:
        name, ext = os.path.splitext(sanitized)
        sanitized = name[:max_length - len(ext)] + ext
    
    return sanitized


def safe_move(source: Path, destination: Path, dry_run: bool = False) -> bool:
    """
    Safely move a file to destination
    
    Args:
        source: Source file path
        destination: Destination file path
        dry_run: If True, don't actually move
    
    Returns:
        True if successful, False otherwise
    """
    try:
        if dry_run:
            logger.info(f"[DRY RUN] Would move: {source} -> {destination}")
            return True
        
        # Create parent directory if it doesn't exist
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        # Handle duplicates
        if destination.exists():
            destination = get_unique_filename(destination)
        
        # Move file
        source.replace(destination)
        logger.info(f"Moved: {source} -> {destination}")
        return True
    
    except Exception as e:
        logger.error(f"Error moving {source} to {destination}: {e}")
        return False


def get_unique_filename(file_path: Path) -> Path:
    """
    Get a unique filename if file already exists
    
    Args:
        file_path: Original file path
    
    Returns:
        Unique file path
    """
    if not file_path.exists():
        return file_path
    
    counter = 1
    stem = file_path.stem
    suffix = file_path.suffix
    parent = file_path.parent
    
    while True:
        new_name = f"{stem}_{counter}{suffix}"
        new_path = parent / new_name
        if not new_path.exists():
            return new_path
        counter += 1


def is_hidden_file(file_path: Path) -> bool:
    """Check if file is hidden"""
    # Unix hidden files start with .
    if file_path.name.startswith('.'):
        return True
    
    # Windows hidden files
    if os.name == 'nt':
        try:
            import ctypes
            attrs = ctypes.windll.kernel32.GetFileAttributesW(str(file_path))
            return attrs != -1 and attrs & 2  # FILE_ATTRIBUTE_HIDDEN
        except:
            pass
    
    return False


def format_duration(seconds: float) -> str:
    """Format duration in human-readable format"""
    return humanize.naturaldelta(seconds)


def extract_keywords_from_text(text: str, max_keywords: int = 10) -> List[str]:
    """
    Extract keywords from text (simple implementation)
    
    Args:
        text: Input text
        max_keywords: Maximum number of keywords
    
    Returns:
        List of keywords
    """
    # Remove special characters and convert to lowercase
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    
    # Split into words
    words = text.split()
    
    # Common stop words to filter out
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'is', 'was', 'are', 'were', 'been', 'be',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these',
        'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'what', 'which',
        'who', 'when', 'where', 'why', 'how'
    }
    
    # Filter words
    filtered_words = [w for w in words if w not in stop_words and len(w) > 3]
    
    # Count frequency
    word_freq = {}
    for word in filtered_words:
        word_freq[word] = word_freq.get(word, 0) + 1
    
    # Sort by frequency and return top keywords
    sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    return [word for word, freq in sorted_words[:max_keywords]]


def get_file_info(file_path: Path) -> Dict[str, Any]:
    """
    Get comprehensive file information
    
    Args:
        file_path: Path to file
    
    Returns:
        Dictionary with file information
    """
    try:
        stat = file_path.stat()
        
        return {
            'name': file_path.name,
            'path': str(file_path.absolute()),
            'size': stat.st_size,
            'size_formatted': get_file_size_formatted(stat.st_size),
            'extension': file_path.suffix.lower(),
            'created': get_creation_date(file_path),
            'modified': get_modification_date(file_path),
            'is_hidden': is_hidden_file(file_path),
            'is_symlink': file_path.is_symlink(),
        }
    except Exception as e:
        logger.error(f"Error getting file info for {file_path}: {e}")
        return {}


def create_directory_structure(base_path: Path, categories: Dict[str, Any]) -> None:
    """
    Create directory structure for organized files
    
    Args:
        base_path: Base path for organization
        categories: Categories configuration
    """
    try:
        base_path.mkdir(parents=True, exist_ok=True)
        
        for category, config in categories.items():
            folder_name = config.get('folder', category)
            category_path = base_path / folder_name
            category_path.mkdir(parents=True, exist_ok=True)
            
            # Create subcategories if defined
            subcategories = config.get('subcategories', {})
            for subcat_name in subcategories.keys():
                subcat_path = category_path / subcat_name
                subcat_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Created directory structure at {base_path}")
    
    except Exception as e:
        logger.error(f"Error creating directory structure: {e}")


def delete_empty_folders(root_path: Path, dry_run: bool = False) -> int:
    """
    Delete empty folders recursively
    
    Args:
        root_path: Root path to scan
        dry_run: If True, don't actually delete
    
    Returns:
        Number of folders deleted
    """
    deleted_count = 0
    
    try:
        # Walk bottom-up so we can delete parent folders after children
        for dirpath, dirnames, filenames in os.walk(str(root_path), topdown=False):
            dir_path = Path(dirpath)
            
            # Skip the root directory
            if dir_path == root_path:
                continue
            
            # Check if directory is empty
            try:
                if not any(dir_path.iterdir()):
                    if dry_run:
                        logger.info(f"[DRY RUN] Would delete empty folder: {dir_path}")
                    else:
                        dir_path.rmdir()
                        logger.info(f"Deleted empty folder: {dir_path}")
                    deleted_count += 1
            except Exception as e:
                logger.debug(f"Could not delete {dir_path}: {e}")
    
    except Exception as e:
        logger.error(f"Error deleting empty folders: {e}")
    
    return deleted_count

