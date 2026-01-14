"""
Metadata Extraction and EXIF Data Processing
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
import exifread
from PIL import Image
from PIL.ExifTags import TAGS

from src.config import config
from src.logger import logger


class MetadataExtractor:
    """Extract metadata from various file types"""
    
    def __init__(self):
        pass
    
    def extract_image_exif(self, image_path: Path) -> Dict[str, Any]:
        """
        Extract EXIF data from image
        
        Args:
            image_path: Path to image file
        
        Returns:
            Dictionary with EXIF data
        """
        exif_data = {}
        
        try:
            # Try with PIL first
            with Image.open(image_path) as img:
                exif_raw = img._getexif()
                
                if exif_raw:
                    for tag_id, value in exif_raw.items():
                        tag = TAGS.get(tag_id, tag_id)
                        
                        # Convert bytes to string
                        if isinstance(value, bytes):
                            try:
                                value = value.decode('utf-8', errors='ignore')
                            except:
                                value = str(value)
                        
                        exif_data[tag] = value
        
        except Exception as e:
            logger.debug(f"PIL EXIF extraction failed for {image_path}: {e}")
        
        # If PIL fails, try exifread
        if not exif_data:
            try:
                with open(image_path, 'rb') as f:
                    tags = exifread.process_file(f, details=False)
                    
                    for tag, value in tags.items():
                        exif_data[tag] = str(value)
            
            except Exception as e:
                logger.debug(f"exifread extraction failed for {image_path}: {e}")
        
        return exif_data
    
    def extract_image_metadata(self, image_path: Path) -> Dict[str, Any]:
        """
        Extract comprehensive image metadata
        
        Args:
            image_path: Path to image
        
        Returns:
            Metadata dictionary
        """
        metadata = {
            'file': str(image_path),
            'format': None,
            'mode': None,
            'size': None,
            'width': None,
            'height': None,
            'dpi': None,
            'camera': {},
            'location': {},
            'datetime': None,
            'exif': {}
        }
        
        try:
            with Image.open(image_path) as img:
                metadata['format'] = img.format
                metadata['mode'] = img.mode
                metadata['size'] = f"{img.width} x {img.height}"
                metadata['width'] = img.width
                metadata['height'] = img.height
                
                # Get DPI
                dpi = img.info.get('dpi')
                if dpi:
                    metadata['dpi'] = dpi
            
            # Extract EXIF
            exif_data = self.extract_image_exif(image_path)
            metadata['exif'] = exif_data
            
            # Parse important EXIF fields
            if exif_data:
                # Camera info
                metadata['camera'] = {
                    'make': exif_data.get('Make', exif_data.get('Image Make')),
                    'model': exif_data.get('Model', exif_data.get('Image Model')),
                    'software': exif_data.get('Software', exif_data.get('Image Software'))
                }
                
                # GPS Location
                gps_lat = exif_data.get('GPSLatitude', exif_data.get('GPS GPSLatitude'))
                gps_lon = exif_data.get('GPSLongitude', exif_data.get('GPS GPSLongitude'))
                
                if gps_lat and gps_lon:
                    metadata['location'] = {
                        'latitude': str(gps_lat),
                        'longitude': str(gps_lon)
                    }
                
                # Date taken
                date_taken = (exif_data.get('DateTimeOriginal') or 
                            exif_data.get('DateTime') or 
                            exif_data.get('EXIF DateTimeOriginal'))
                
                if date_taken:
                    metadata['datetime'] = str(date_taken)
        
        except Exception as e:
            logger.error(f"Error extracting image metadata from {image_path}: {e}")
        
        return metadata
    
    def extract_pdf_metadata(self, pdf_path: Path) -> Dict[str, Any]:
        """
        Extract metadata from PDF file
        
        Args:
            pdf_path: Path to PDF
        
        Returns:
            Metadata dictionary
        """
        metadata = {
            'file': str(pdf_path),
            'title': None,
            'author': None,
            'subject': None,
            'creator': None,
            'producer': None,
            'creation_date': None,
            'modification_date': None,
            'pages': 0
        }
        
        try:
            import PyPDF2
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Basic info
                metadata['pages'] = len(pdf_reader.pages)
                
                # Document info
                if pdf_reader.metadata:
                    info = pdf_reader.metadata
                    metadata['title'] = info.get('/Title', info.get('title'))
                    metadata['author'] = info.get('/Author', info.get('author'))
                    metadata['subject'] = info.get('/Subject', info.get('subject'))
                    metadata['creator'] = info.get('/Creator', info.get('creator'))
                    metadata['producer'] = info.get('/Producer', info.get('producer'))
                    metadata['creation_date'] = info.get('/CreationDate', info.get('creationDate'))
                    metadata['modification_date'] = info.get('/ModDate', info.get('modDate'))
        
        except Exception as e:
            logger.error(f"Error extracting PDF metadata from {pdf_path}: {e}")
        
        return metadata
    
    def extract_document_metadata(self, doc_path: Path) -> Dict[str, Any]:
        """
        Extract metadata from Word document
        
        Args:
            doc_path: Path to document
        
        Returns:
            Metadata dictionary
        """
        metadata = {
            'file': str(doc_path),
            'title': None,
            'author': None,
            'subject': None,
            'keywords': None,
            'created': None,
            'modified': None,
            'last_modified_by': None
        }
        
        try:
            import docx
            
            doc = docx.Document(doc_path)
            core_props = doc.core_properties
            
            metadata['title'] = core_props.title
            metadata['author'] = core_props.author
            metadata['subject'] = core_props.subject
            metadata['keywords'] = core_props.keywords
            metadata['created'] = core_props.created
            metadata['modified'] = core_props.modified
            metadata['last_modified_by'] = core_props.last_modified_by
        
        except Exception as e:
            logger.error(f"Error extracting document metadata from {doc_path}: {e}")
        
        return metadata
    
    def extract_metadata(self, file_path: Path) -> Dict[str, Any]:
        """
        Extract metadata from any supported file type
        
        Args:
            file_path: Path to file
        
        Returns:
            Metadata dictionary
        """
        extension = file_path.suffix.lower()
        
        # Image files
        if extension in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.heic']:
            return self.extract_image_metadata(file_path)
        
        # PDF files
        elif extension == '.pdf':
            return self.extract_pdf_metadata(file_path)
        
        # Word documents
        elif extension in ['.docx', '.doc']:
            return self.extract_document_metadata(file_path)
        
        # Default: basic file info
        else:
            return self._get_basic_file_info(file_path)
    
    def _get_basic_file_info(self, file_path: Path) -> Dict[str, Any]:
        """Get basic file information"""
        try:
            stat = file_path.stat()
            
            return {
                'file': str(file_path),
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'extension': file_path.suffix
            }
        
        except Exception as e:
            logger.error(f"Error getting file info for {file_path}: {e}")
            return {'file': str(file_path)}
    
    def scan_directory_metadata(self, directory: Path, extensions: Optional[list] = None) -> list:
        """
        Scan directory and extract metadata from all files
        
        Args:
            directory: Directory to scan
            extensions: List of extensions to process (None for all)
        
        Returns:
            List of metadata dictionaries
        """
        logger.info(f"Scanning metadata in: {directory}")
        
        metadata_list = []
        files = list(directory.rglob('*'))
        files = [f for f in files if f.is_file()]
        
        if extensions:
            files = [f for f in files if f.suffix.lower() in extensions]
        
        logger.info(f"Processing metadata for {len(files)} files...")
        
        for file_path in files:
            metadata = self.extract_metadata(file_path)
            if metadata:
                metadata_list.append(metadata)
        
        logger.info(f"Extracted metadata from {len(metadata_list)} files")
        
        return metadata_list
    
    def check_sensitive_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check if metadata contains sensitive information
        
        Args:
            metadata: Metadata dictionary
        
        Returns:
            Sensitivity analysis
        """
        sensitivity = {
            'has_sensitive_data': False,
            'sensitive_fields': [],
            'recommendations': []
        }
        
        # Check for GPS location
        if metadata.get('location'):
            sensitivity['has_sensitive_data'] = True
            sensitivity['sensitive_fields'].append('GPS Location')
            sensitivity['recommendations'].append('Remove GPS coordinates before sharing')
        
        # Check for author/creator info
        if metadata.get('author') or metadata.get('creator'):
            sensitivity['has_sensitive_data'] = True
            sensitivity['sensitive_fields'].append('Author/Creator')
            sensitivity['recommendations'].append('Remove author information if needed')
        
        # Check for camera serial number
        exif = metadata.get('exif', {})
        if exif.get('BodySerialNumber') or exif.get('LensSerialNumber'):
            sensitivity['has_sensitive_data'] = True
            sensitivity['sensitive_fields'].append('Serial Numbers')
            sensitivity['recommendations'].append('Remove device serial numbers')
        
        return sensitivity

