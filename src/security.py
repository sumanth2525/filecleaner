"""
Security Scanner - PII Detection and Threat Analysis
"""

import re
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict
import shutil

from src.config import config
from src.logger import logger
from src.classifier import DocumentClassifier


class PIIDetector:
    """Detect Personally Identifiable Information in files"""
    
    def __init__(self):
        self.pii_patterns = config.get_pii_patterns()
        self.classifier = DocumentClassifier()
        
        # Compiled regex patterns for performance
        self._compiled_patterns = {}
        self._compile_patterns()
    
    def _compile_patterns(self) -> None:
        """Compile regex patterns for better performance"""
        for pii_type, pattern_config in self.pii_patterns.items():
            pattern = pattern_config.get('pattern', '')
            if pattern:
                try:
                    self._compiled_patterns[pii_type] = re.compile(pattern, re.IGNORECASE)
                except re.error as e:
                    logger.error(f"Invalid regex pattern for {pii_type}: {e}")
    
    def detect_ssn(self, text: str) -> List[str]:
        """Detect Social Security Numbers"""
        if not config.PII_DETECT_SSN:
            return []
        
        pattern = self._compiled_patterns.get('ssn')
        if pattern:
            matches = pattern.findall(text)
            # Filter out false positives (e.g., phone numbers)
            return [m for m in matches if self._validate_ssn(m)]
        return []
    
    def _validate_ssn(self, ssn: str) -> bool:
        """Validate SSN format"""
        # Remove hyphens
        digits = ssn.replace('-', '')
        
        # Check length
        if len(digits) != 9:
            return False
        
        # Check for invalid patterns
        invalid_patterns = ['000', '666']
        if any(digits.startswith(p) for p in invalid_patterns):
            return False
        
        return True
    
    def detect_phone(self, text: str) -> List[str]:
        """Detect phone numbers"""
        if not config.PII_DETECT_PHONE:
            return []
        
        pattern = self._compiled_patterns.get('phone')
        if pattern:
            return pattern.findall(text)
        return []
    
    def detect_email(self, text: str) -> List[str]:
        """Detect email addresses"""
        if not config.PII_DETECT_EMAIL:
            return []
        
        pattern = self._compiled_patterns.get('email')
        if pattern:
            return pattern.findall(text)
        return []
    
    def detect_credit_card(self, text: str) -> List[str]:
        """Detect credit card numbers"""
        if not config.PII_DETECT_CREDIT_CARD:
            return []
        
        pattern = self._compiled_patterns.get('credit_card')
        if pattern:
            matches = pattern.findall(text)
            # Validate with Luhn algorithm
            return [m for m in matches if self._luhn_check(m)]
        return []
    
    def _luhn_check(self, card_number: str) -> bool:
        """Validate credit card number using Luhn algorithm"""
        # Remove spaces and hyphens
        digits = re.sub(r'[-\s]', '', card_number)
        
        if not digits.isdigit():
            return False
        
        # Luhn algorithm
        total = 0
        reverse_digits = digits[::-1]
        
        for i, digit in enumerate(reverse_digits):
            n = int(digit)
            if i % 2 == 1:
                n *= 2
                if n > 9:
                    n -= 9
            total += n
        
        return total % 10 == 0
    
    def detect_bank_account(self, text: str) -> List[str]:
        """Detect bank account numbers"""
        if not config.PII_DETECT_BANK_ACCOUNT:
            return []
        
        pattern = self._compiled_patterns.get('bank_account')
        if pattern:
            return pattern.findall(text)
        return []
    
    def scan_text(self, text: str) -> Dict[str, Any]:
        """
        Scan text for all PII types
        
        Args:
            text: Text to scan
        
        Returns:
            Dictionary with PII findings
        """
        findings = {
            'has_pii': False,
            'pii_types': [],
            'details': {},
            'severity': 'LOW'
        }
        
        # Detect each PII type
        ssn_list = self.detect_ssn(text)
        phone_list = self.detect_phone(text)
        email_list = self.detect_email(text)
        credit_card_list = self.detect_credit_card(text)
        bank_account_list = self.detect_bank_account(text)
        
        # Compile results
        if ssn_list:
            findings['pii_types'].append('SSN')
            findings['details']['ssn'] = {
                'count': len(ssn_list),
                'redacted': [self._redact_ssn(s) for s in ssn_list]
            }
            findings['severity'] = 'HIGH'
        
        if credit_card_list:
            findings['pii_types'].append('Credit Card')
            findings['details']['credit_card'] = {
                'count': len(credit_card_list),
                'redacted': [self._redact_credit_card(c) for c in credit_card_list]
            }
            findings['severity'] = 'HIGH'
        
        if bank_account_list:
            findings['pii_types'].append('Bank Account')
            findings['details']['bank_account'] = {
                'count': len(bank_account_list),
                'redacted': ['****' + ba[-4:] for ba in bank_account_list]
            }
            findings['severity'] = 'HIGH'
        
        if email_list:
            findings['pii_types'].append('Email')
            findings['details']['email'] = {
                'count': len(email_list),
                'samples': email_list[:5]  # First 5 emails
            }
            if findings['severity'] == 'LOW':
                findings['severity'] = 'MEDIUM'
        
        if phone_list:
            findings['pii_types'].append('Phone')
            findings['details']['phone'] = {
                'count': len(phone_list),
                'samples': phone_list[:5]
            }
            if findings['severity'] == 'LOW':
                findings['severity'] = 'MEDIUM'
        
        findings['has_pii'] = bool(findings['pii_types'])
        
        return findings
    
    def _redact_ssn(self, ssn: str) -> str:
        """Redact SSN for display"""
        return '***-**-' + ssn[-4:]
    
    def _redact_credit_card(self, card: str) -> str:
        """Redact credit card for display"""
        digits = re.sub(r'[-\s]', '', card)
        return '**** **** **** ' + digits[-4:]
    
    def scan_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Scan file for PII
        
        Args:
            file_path: Path to file
        
        Returns:
            PII scan results
        """
        result = {
            'file': str(file_path),
            'scanned': False,
            'pii_found': False,
            'findings': {}
        }
        
        try:
            # Extract text from file
            text = self.classifier.extract_text(file_path)
            
            if not text:
                return result
            
            # Scan for PII
            findings = self.scan_text(text)
            
            result['scanned'] = True
            result['pii_found'] = findings['has_pii']
            result['findings'] = findings
            
            if findings['has_pii']:
                logger.warning(f"PII detected in {file_path.name}: {', '.join(findings['pii_types'])}")
        
        except Exception as e:
            logger.error(f"Error scanning file {file_path}: {e}")
        
        return result


class ThreatScanner:
    """Scan files for security threats"""
    
    def __init__(self):
        self.security_rules = config.get_security_rules()
        self.suspicious_extensions = self.security_rules.get('suspicious_extensions', [])
        self.quarantine_keywords = self.security_rules.get('quarantine_keywords', [])
    
    def check_suspicious_extension(self, file_path: Path) -> Tuple[bool, str]:
        """
        Check if file has suspicious double extension
        
        Args:
            file_path: Path to file
        
        Returns:
            Tuple of (is_suspicious, reason)
        """
        filename = file_path.name.lower()
        
        for sus_ext in self.suspicious_extensions:
            if filename.endswith(sus_ext):
                return True, f"Suspicious extension: {sus_ext}"
        
        # Check for double extensions
        parts = filename.split('.')
        if len(parts) > 2:
            # Check if second-to-last part looks like a file extension
            potential_ext = '.' + parts[-2]
            common_exts = ['.jpg', '.pdf', '.txt', '.doc', '.png']
            if potential_ext in common_exts and parts[-1] in ['exe', 'bat', 'cmd', 'scr']:
                return True, f"Double extension detected: {potential_ext}.{parts[-1]}"
        
        return False, ""
    
    def check_file_size(self, file_path: Path) -> Tuple[bool, str]:
        """Check for suspicious file sizes"""
        try:
            size = file_path.stat().st_size
            max_size = self.security_rules.get('max_file_size_mb', 500) * 1024 * 1024
            min_size = self.security_rules.get('min_file_size_bytes', 0)
            
            if size > max_size:
                return True, f"File too large: {size / (1024*1024):.2f} MB"
            
            if size < min_size and size > 0:
                return True, f"File too small: {size} bytes"
        
        except Exception as e:
            logger.error(f"Error checking file size for {file_path}: {e}")
        
        return False, ""
    
    def check_malicious_keywords(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Check filename for malicious keywords"""
        filename = file_path.name.lower()
        found_keywords = []
        
        for keyword in self.quarantine_keywords:
            if keyword.lower() in filename:
                found_keywords.append(keyword)
        
        return bool(found_keywords), found_keywords
    
    def scan_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Perform comprehensive threat scan on file
        
        Args:
            file_path: Path to file
        
        Returns:
            Threat scan results
        """
        result = {
            'file': str(file_path),
            'is_threat': False,
            'threat_level': 'LOW',
            'threats': [],
            'should_quarantine': False
        }
        
        try:
            # Check suspicious extension
            is_sus_ext, ext_reason = self.check_suspicious_extension(file_path)
            if is_sus_ext:
                result['threats'].append({
                    'type': 'suspicious_extension',
                    'description': ext_reason
                })
                result['threat_level'] = 'HIGH'
                result['should_quarantine'] = True
            
            # Check file size
            is_sus_size, size_reason = self.check_file_size(file_path)
            if is_sus_size:
                result['threats'].append({
                    'type': 'suspicious_size',
                    'description': size_reason
                })
                if result['threat_level'] == 'LOW':
                    result['threat_level'] = 'MEDIUM'
            
            # Check malicious keywords
            has_keywords, keywords = self.check_malicious_keywords(file_path)
            if has_keywords:
                result['threats'].append({
                    'type': 'malicious_keywords',
                    'description': f"Suspicious keywords: {', '.join(keywords)}"
                })
                result['threat_level'] = 'HIGH'
                result['should_quarantine'] = True
            
            result['is_threat'] = bool(result['threats'])
            
            if result['is_threat']:
                logger.warning(f"Threat detected in {file_path.name}: {result['threat_level']}")
        
        except Exception as e:
            logger.error(f"Error scanning file {file_path}: {e}")
        
        return result
    
    def quarantine_file(self, file_path: Path, dry_run: bool = False) -> bool:
        """
        Move suspicious file to quarantine folder
        
        Args:
            file_path: Path to file
            dry_run: Simulation mode
        
        Returns:
            True if successful
        """
        try:
            quarantine_path = config.QUARANTINE_PATH / file_path.name
            
            # Handle duplicates in quarantine
            counter = 1
            while quarantine_path.exists():
                quarantine_path = config.QUARANTINE_PATH / f"{file_path.stem}_{counter}{file_path.suffix}"
                counter += 1
            
            if dry_run:
                logger.info(f"[DRY RUN] Would quarantine: {file_path} -> {quarantine_path}")
                return True
            
            shutil.move(str(file_path), str(quarantine_path))
            logger.warning(f"Quarantined: {file_path.name} -> {quarantine_path}")
            return True
        
        except Exception as e:
            logger.error(f"Error quarantining file {file_path}: {e}")
            return False


class SecurityScanner:
    """Combined security scanner (PII + Threats)"""
    
    def __init__(self):
        self.pii_detector = PIIDetector()
        self.threat_scanner = ThreatScanner()
    
    def scan_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Perform comprehensive security scan
        
        Args:
            file_path: Path to file
        
        Returns:
            Complete scan results
        """
        result = {
            'file': str(file_path),
            'pii_scan': {},
            'threat_scan': {},
            'risk_level': 'LOW',
            'requires_action': False
        }
        
        # PII scan (only for document files)
        if file_path.suffix.lower() in ['.pdf', '.doc', '.docx', '.txt']:
            if config.SCAN_FOR_PII:
                result['pii_scan'] = self.pii_detector.scan_file(file_path)
        
        # Threat scan
        result['threat_scan'] = self.threat_scanner.scan_file(file_path)
        
        # Determine overall risk level
        pii_found = result['pii_scan'].get('pii_found', False)
        is_threat = result['threat_scan'].get('is_threat', False)
        
        if is_threat:
            result['risk_level'] = result['threat_scan']['threat_level']
            result['requires_action'] = result['threat_scan']['should_quarantine']
        elif pii_found:
            pii_severity = result['pii_scan']['findings'].get('severity', 'LOW')
            result['risk_level'] = pii_severity
        
        return result
    
    def scan_directory(self, directory: Path, max_files: int = 1000) -> Dict[str, Any]:
        """
        Scan entire directory for security issues
        
        Args:
            directory: Directory to scan
            max_files: Maximum files to scan
        
        Returns:
            Summary of findings
        """
        summary = {
            'total_files': 0,
            'files_with_pii': 0,
            'files_with_threats': 0,
            'high_risk_files': 0,
            'quarantined_files': 0,
            'details': []
        }
        
        logger.info(f"Starting security scan of: {directory}")
        
        try:
            files = list(directory.rglob('*'))
            files = [f for f in files if f.is_file()][:max_files]
            
            summary['total_files'] = len(files)
            
            for file_path in files:
                scan_result = self.scan_file(file_path)
                
                if scan_result['pii_scan'].get('pii_found'):
                    summary['files_with_pii'] += 1
                
                if scan_result['threat_scan'].get('is_threat'):
                    summary['files_with_threats'] += 1
                
                if scan_result['risk_level'] == 'HIGH':
                    summary['high_risk_files'] += 1
                    summary['details'].append(scan_result)
                
                # Quarantine if necessary
                if scan_result['requires_action']:
                    if self.threat_scanner.quarantine_file(file_path):
                        summary['quarantined_files'] += 1
        
        except Exception as e:
            logger.error(f"Error during directory scan: {e}")
        
        logger.info(f"Security scan complete: {summary['files_with_pii']} PII files, "
                   f"{summary['files_with_threats']} threats, "
                   f"{summary['quarantined_files']} quarantined")
        
        return summary

