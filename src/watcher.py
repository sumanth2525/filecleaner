"""
Background File Watcher Service
Automatically organize files as they appear in watched folders
"""

import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from src.config import config
from src.logger import logger
from src.organizer import FileOrganizer
from src.classifier import SmartOrganizer
from src.security import SecurityScanner


class FileOrganizerHandler(FileSystemEventHandler):
    """Handle file system events"""
    
    def __init__(self, destination_path: str, use_smart_classification: bool = False,
                 scan_security: bool = True):
        super().__init__()
        self.destination_path = Path(destination_path)
        self.use_smart_classification = use_smart_classification
        self.scan_security = scan_security
        self.security_scanner = SecurityScanner() if scan_security else None
        
        # Track recently processed files to avoid duplicates
        self.processed_files: Dict[str, float] = {}
        self.processing_window = 5.0  # seconds
    
    def _should_process(self, file_path: Path) -> bool:
        """Check if file should be processed"""
        # Skip if already processed recently
        file_key = str(file_path)
        if file_key in self.processed_files:
            elapsed = time.time() - self.processed_files[file_key]
            if elapsed < self.processing_window:
                return False
        
        # Skip hidden files
        if file_path.name.startswith('.'):
            return False
        
        # Skip if file doesn't exist or isn't a file
        if not file_path.exists() or not file_path.is_file():
            return False
        
        # Skip temporary files
        temp_extensions = ['.tmp', '.temp', '.crdownload', '.part']
        if file_path.suffix.lower() in temp_extensions:
            return False
        
        # Skip files in skip list
        skip_files = config.get_skip_files()
        if file_path.name in skip_files:
            return False
        
        return True
    
    def _wait_for_file_stable(self, file_path: Path, timeout: float = 10.0) -> bool:
        """
        Wait for file to be completely written
        
        Args:
            file_path: Path to file
            timeout: Maximum wait time in seconds
        
        Returns:
            True if file is stable, False if timeout
        """
        start_time = time.time()
        last_size = -1
        
        while time.time() - start_time < timeout:
            try:
                current_size = file_path.stat().st_size
                
                if current_size == last_size and current_size > 0:
                    # File size hasn't changed, assume it's complete
                    time.sleep(0.5)  # Extra safety delay
                    return True
                
                last_size = current_size
                time.sleep(0.5)
            
            except Exception as e:
                logger.debug(f"Error checking file stability: {e}")
                time.sleep(0.5)
        
        return False
    
    def process_file(self, file_path: Path) -> None:
        """
        Process a new file
        
        Args:
            file_path: Path to file
        """
        try:
            logger.info(f"Processing new file: {file_path}")
            
            # Wait for file to be completely written
            if not self._wait_for_file_stable(file_path):
                logger.warning(f"File not stable after timeout: {file_path}")
                return
            
            # Security scan
            if self.scan_security and self.security_scanner:
                scan_result = self.security_scanner.scan_file(file_path)
                
                if scan_result['requires_action']:
                    logger.warning(f"Security threat detected, quarantining: {file_path}")
                    self.security_scanner.threat_scanner.quarantine_file(file_path)
                    self.processed_files[str(file_path)] = time.time()
                    return
            
            # Organize file
            if self.use_smart_classification:
                # Use smart document classification
                from src.classifier import DocumentClassifier
                classifier = DocumentClassifier()
                
                if file_path.suffix.lower() in classifier.get_supported_extensions():
                    classification = classifier.classify_document(file_path)
                    
                    if classification['classified']:
                        dest_folder = self.destination_path / classification['folder']
                        dest_path = dest_folder / file_path.name
                        
                        from src.utils import safe_move
                        safe_move(file_path, dest_path, dry_run=False)
                    else:
                        # Fall back to regular organization
                        self._organize_file_regular(file_path)
                else:
                    self._organize_file_regular(file_path)
            else:
                self._organize_file_regular(file_path)
            
            # Mark as processed
            self.processed_files[str(file_path)] = time.time()
            
            # Clean up old entries
            current_time = time.time()
            self.processed_files = {
                k: v for k, v in self.processed_files.items()
                if current_time - v < self.processing_window * 10
            }
        
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {e}")
    
    def _organize_file_regular(self, file_path: Path) -> None:
        """Organize file using regular categorization"""
        from src.organizer import FileOrganizer
        
        # Create a temporary organizer for this file
        organizer = FileOrganizer(
            str(file_path.parent),
            str(self.destination_path),
            dry_run=False
        )
        
        organizer.organize_file(file_path)
    
    def on_created(self, event: FileSystemEvent) -> None:
        """Called when a file is created"""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        if self._should_process(file_path):
            # Small delay to ensure file is ready
            time.sleep(1.0)
            self.process_file(file_path)
    
    def on_moved(self, event: FileSystemEvent) -> None:
        """Called when a file is moved"""
        if event.is_directory:
            return
        
        # Process destination file
        file_path = Path(event.dest_path)
        
        if self._should_process(file_path):
            time.sleep(1.0)
            self.process_file(file_path)


class FileWatcher:
    """Background file watcher service"""
    
    def __init__(self, watch_paths: List[str], destination_path: str,
                 use_smart_classification: bool = False, scan_security: bool = True):
        """
        Initialize file watcher
        
        Args:
            watch_paths: List of paths to watch
            destination_path: Destination for organized files
            use_smart_classification: Use document classification
            scan_security: Scan for security threats
        """
        self.watch_paths = [Path(p) for p in watch_paths]
        self.destination_path = Path(destination_path)
        self.use_smart_classification = use_smart_classification
        self.scan_security = scan_security
        
        self.observer = Observer()
        self.handler = FileOrganizerHandler(
            destination_path,
            use_smart_classification=use_smart_classification,
            scan_security=scan_security
        )
        
        # Validate paths
        for watch_path in self.watch_paths:
            if not watch_path.exists():
                raise FileNotFoundError(f"Watch path does not exist: {watch_path}")
    
    def start(self) -> None:
        """Start watching"""
        logger.info("Starting file watcher...")
        
        for watch_path in self.watch_paths:
            self.observer.schedule(self.handler, str(watch_path), recursive=False)
            logger.info(f"Watching: {watch_path}")
        
        self.observer.start()
        logger.info("File watcher started successfully")
    
    def stop(self) -> None:
        """Stop watching"""
        logger.info("Stopping file watcher...")
        self.observer.stop()
        self.observer.join()
        logger.info("File watcher stopped")
    
    def run(self) -> None:
        """Run watcher (blocking)"""
        self.start()
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def is_alive(self) -> bool:
        """Check if watcher is running"""
        return self.observer.is_alive()


def run_watcher_daemon(watch_paths: List[str], destination_path: str,
                      use_smart_classification: bool = False,
                      scan_security: bool = True) -> None:
    """
    Run file watcher as a daemon
    
    Args:
        watch_paths: Paths to watch
        destination_path: Destination for organized files
        use_smart_classification: Use document classification
        scan_security: Scan for security threats
    """
    watcher = FileWatcher(
        watch_paths,
        destination_path,
        use_smart_classification=use_smart_classification,
        scan_security=scan_security
    )
    
    logger.info("Starting file organizer daemon...")
    logger.info(f"Watching: {', '.join(watch_paths)}")
    logger.info(f"Destination: {destination_path}")
    logger.info("Press Ctrl+C to stop")
    
    watcher.run()

