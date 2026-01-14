"""
Duplicate File Finder
Detect duplicate files using hash, content, and image similarity
"""

import hashlib
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple
from collections import defaultdict
import imagehash
from PIL import Image

from src.config import config
from src.logger import logger
from src.utils import get_file_hash, get_file_size_formatted


class DuplicateFinder:
    """Find duplicate files using various methods"""
    
    def __init__(self):
        self.duplicate_config = config.get_duplicate_config()
        self.methods = self.duplicate_config.get('methods', ['hash'])
        self.similarity_threshold = self.duplicate_config.get('similarity_threshold', 0.95)
        
        # Storage for found duplicates
        self.hash_map: Dict[str, List[Path]] = defaultdict(list)
        self.image_hash_map: Dict[str, List[Path]] = defaultdict(list)
        self.duplicates: List[Dict[str, Any]] = []
    
    def find_by_hash(self, files: List[Path]) -> Dict[str, List[Path]]:
        """
        Find exact duplicates using file hash (MD5)
        
        Args:
            files: List of file paths
        
        Returns:
            Dictionary mapping hash to list of duplicate files
        """
        logger.info(f"Finding duplicates by hash for {len(files)} files...")
        hash_map = defaultdict(list)
        
        for file_path in files:
            try:
                file_hash = get_file_hash(file_path, algorithm='md5')
                if file_hash:
                    hash_map[file_hash].append(file_path)
            except Exception as e:
                logger.error(f"Error hashing file {file_path}: {e}")
        
        # Filter to only duplicates (hash with more than one file)
        duplicates = {h: paths for h, paths in hash_map.items() if len(paths) > 1}
        
        logger.info(f"Found {len(duplicates)} groups of duplicate files by hash")
        return duplicates
    
    def find_by_size_and_name(self, files: List[Path]) -> Dict[Tuple[int, str], List[Path]]:
        """
        Find potential duplicates by size and name
        
        Args:
            files: List of file paths
        
        Returns:
            Dictionary mapping (size, name) to list of files
        """
        logger.info("Finding duplicates by size and name...")
        size_name_map = defaultdict(list)
        
        for file_path in files:
            try:
                size = file_path.stat().st_size
                name = file_path.name.lower()
                size_name_map[(size, name)].append(file_path)
            except Exception as e:
                logger.error(f"Error getting file info for {file_path}: {e}")
        
        # Filter to only potential duplicates
        duplicates = {key: paths for key, paths in size_name_map.items() if len(paths) > 1}
        
        logger.info(f"Found {len(duplicates)} groups of potential duplicates by size/name")
        return duplicates
    
    def calculate_image_hash(self, image_path: Path) -> str:
        """
        Calculate perceptual hash for image
        
        Args:
            image_path: Path to image
        
        Returns:
            Image hash string
        """
        try:
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                
                # Calculate perceptual hash
                phash = imagehash.phash(img)
                return str(phash)
        
        except Exception as e:
            logger.error(f"Error calculating image hash for {image_path}: {e}")
            return ""
    
    def find_similar_images(self, image_files: List[Path], threshold: int = 5) -> Dict[str, List[Path]]:
        """
        Find similar images using perceptual hashing
        
        Args:
            image_files: List of image file paths
            threshold: Hamming distance threshold (lower = more similar)
        
        Returns:
            Dictionary of similar image groups
        """
        logger.info(f"Finding similar images from {len(image_files)} files...")
        
        # Calculate hashes for all images
        image_hashes: Dict[Path, str] = {}
        for image_path in image_files:
            img_hash = self.calculate_image_hash(image_path)
            if img_hash:
                image_hashes[image_path] = img_hash
        
        # Find similar images
        similar_groups = []
        processed: Set[Path] = set()
        
        for path1, hash1 in image_hashes.items():
            if path1 in processed:
                continue
            
            group = [path1]
            processed.add(path1)
            
            for path2, hash2 in image_hashes.items():
                if path2 in processed:
                    continue
                
                # Calculate Hamming distance
                try:
                    h1 = imagehash.hex_to_hash(hash1)
                    h2 = imagehash.hex_to_hash(hash2)
                    distance = h1 - h2
                    
                    if distance <= threshold:
                        group.append(path2)
                        processed.add(path2)
                except Exception as e:
                    logger.debug(f"Error comparing hashes: {e}")
            
            if len(group) > 1:
                similar_groups.append(group)
        
        logger.info(f"Found {len(similar_groups)} groups of similar images")
        
        # Convert to dictionary format
        result = {}
        for i, group in enumerate(similar_groups):
            result[f"group_{i}"] = group
        
        return result
    
    def find_duplicates(self, directory: Path, recursive: bool = True) -> Dict[str, Any]:
        """
        Find all types of duplicates in directory
        
        Args:
            directory: Directory to scan
            recursive: Scan subdirectories
        
        Returns:
            Summary of duplicates found
        """
        logger.info(f"Scanning for duplicates in: {directory}")
        
        # Collect files
        if recursive:
            files = [f for f in directory.rglob('*') if f.is_file()]
        else:
            files = [f for f in directory.glob('*') if f.is_file()]
        
        logger.info(f"Found {len(files)} files to analyze")
        
        summary = {
            'total_files': len(files),
            'duplicate_groups': [],
            'total_duplicates': 0,
            'wasted_space': 0,
            'methods_used': self.methods
        }
        
        # Method 1: Find by hash
        if 'hash' in self.methods:
            hash_duplicates = self.find_by_hash(files)
            
            for file_hash, duplicate_files in hash_duplicates.items():
                # Keep oldest file, mark others as duplicates
                sorted_files = sorted(duplicate_files, key=lambda f: f.stat().st_mtime)
                original = sorted_files[0]
                duplicates = sorted_files[1:]
                
                # Calculate wasted space
                file_size = original.stat().st_size
                wasted = file_size * len(duplicates)
                
                group = {
                    'method': 'exact_hash',
                    'hash': file_hash,
                    'original': str(original),
                    'duplicates': [str(d) for d in duplicates],
                    'count': len(duplicates),
                    'file_size': file_size,
                    'file_size_formatted': get_file_size_formatted(file_size),
                    'wasted_space': wasted,
                    'wasted_space_formatted': get_file_size_formatted(wasted)
                }
                
                summary['duplicate_groups'].append(group)
                summary['total_duplicates'] += len(duplicates)
                summary['wasted_space'] += wasted
        
        # Method 2: Find similar images
        if 'image' in self.methods:
            # Filter image files
            image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff'}
            image_files = [f for f in files if f.suffix.lower() in image_extensions]
            
            if image_files:
                similar_images = self.find_similar_images(image_files)
                
                for group_id, similar_files in similar_images.items():
                    sorted_files = sorted(similar_files, key=lambda f: f.stat().st_mtime)
                    original = sorted_files[0]
                    duplicates = sorted_files[1:]
                    
                    # Calculate wasted space (approximate)
                    total_size = sum(f.stat().st_size for f in duplicates)
                    
                    group = {
                        'method': 'similar_image',
                        'group_id': group_id,
                        'original': str(original),
                        'duplicates': [str(d) for d in duplicates],
                        'count': len(duplicates),
                        'wasted_space': total_size,
                        'wasted_space_formatted': get_file_size_formatted(total_size)
                    }
                    
                    summary['duplicate_groups'].append(group)
                    summary['wasted_space'] += total_size
        
        summary['wasted_space_formatted'] = get_file_size_formatted(summary['wasted_space'])
        
        logger.info(f"Duplicate scan complete: {summary['total_duplicates']} duplicates found, "
                   f"{summary['wasted_space_formatted']} wasted space")
        
        return summary
    
    def remove_duplicates(self, summary: Dict[str, Any], dry_run: bool = True, 
                         keep_newest: bool = False) -> Dict[str, Any]:
        """
        Remove duplicate files
        
        Args:
            summary: Duplicate summary from find_duplicates()
            dry_run: If True, don't actually delete
            keep_newest: If True, keep newest file instead of oldest
        
        Returns:
            Removal statistics
        """
        stats = {
            'files_removed': 0,
            'space_freed': 0,
            'errors': []
        }
        
        logger.info(f"{'[DRY RUN] ' if dry_run else ''}Removing duplicates...")
        
        for group in summary['duplicate_groups']:
            duplicates = group['duplicates']
            
            for dup_path_str in duplicates:
                dup_path = Path(dup_path_str)
                
                try:
                    if not dup_path.exists():
                        continue
                    
                    file_size = dup_path.stat().st_size
                    
                    if dry_run:
                        logger.info(f"[DRY RUN] Would delete: {dup_path}")
                    else:
                        dup_path.unlink()
                        logger.info(f"Deleted duplicate: {dup_path}")
                    
                    stats['files_removed'] += 1
                    stats['space_freed'] += file_size
                
                except Exception as e:
                    error_msg = f"Error removing {dup_path}: {e}"
                    logger.error(error_msg)
                    stats['errors'].append(error_msg)
        
        stats['space_freed_formatted'] = get_file_size_formatted(stats['space_freed'])
        
        logger.info(f"{'[DRY RUN] ' if dry_run else ''}Removed {stats['files_removed']} files, "
                   f"freed {stats['space_freed_formatted']}")
        
        return stats

