# 📚 Usage Guide - File Organizer Agent

## Table of Contents
1. [Getting Started](#getting-started)
2. [CLI Examples](#cli-examples)
3. [Web Interface Guide](#web-interface-guide)
4. [Configuration Guide](#configuration-guide)
5. [Best Practices](#best-practices)
6. [Common Workflows](#common-workflows)

---

## Getting Started

### First Run

1. **Install and Configure**
```bash
pip install -r requirements.txt
cp .env.example .env
```

2. **Test with Dry Run**
```bash
python cli.py organize ~/Downloads ~/Test --dry-run
```

3. **Review logs**
```bash
cat logs/file_organizer_*.log
```

---

## CLI Examples

### Basic Operations

#### Organize a Folder
```bash
# Basic organization
python cli.py organize "C:\Users\John\Downloads" "C:\Users\John\Organized"

# With report
python cli.py organize ~/Downloads ~/Organized --report

# Parallel processing disabled
python cli.py organize ~/Downloads ~/Organized --no-parallel
```

#### Smart Document Organization
```bash
# Classify and organize documents
python cli.py smart-organize ~/Documents/Inbox ~/Documents/Organized

# Dry run first
python cli.py smart-organize ~/Documents/Inbox ~/Documents/Organized --dry-run
```

### Duplicate Management

```bash
# Find duplicates
python cli.py duplicates ~/Pictures

# Find and preview removal
python cli.py duplicates ~/Pictures --remove --dry-run

# Actually remove duplicates (will ask for confirmation)
python cli.py duplicates ~/Pictures --remove
```

### Security Scanning

```bash
# Basic security scan
python cli.py security-scan ~/Documents

# With detailed report
python cli.py security-scan ~/Documents --report

# Check specific folder for PII
python cli.py security-scan "~/Documents/Sensitive Files" --report
```

### Metadata Operations

```bash
# Extract all metadata
python cli.py metadata ~/Pictures

# Images only
python cli.py metadata ~/Pictures --images-only

# Check for GPS data in photos before sharing
python cli.py metadata ~/Pictures/ToShare --images-only
```

### Quick Operations

```bash
# Organize Downloads
python cli.py quick --downloads

# Organize Desktop
python cli.py quick --desktop

# Both
python cli.py quick --downloads --desktop

# With dry run
python cli.py quick --downloads --dry-run
```

### Background Watching

```bash
# Watch Downloads folder
python cli.py watch ~/Downloads --destination ~/Organized

# Watch multiple folders
python cli.py watch ~/Downloads ~/Desktop --destination ~/Organized

# With smart classification
python cli.py watch ~/Downloads --destination ~/Organized --smart

# Without security scanning (faster)
python cli.py watch ~/Downloads --destination ~/Organized --no-security
```

---

## Web Interface Guide

### Starting the Web Interface

```bash
python cli.py webui
```

Access at: `http://localhost:8000`

### Web Interface Features

#### 1. Organize Files
- Enter source path (e.g., `C:\Users\John\Downloads`)
- Enter destination path (e.g., `C:\Users\John\Organized`)
- Click "Organize Now"
- View results in real-time

#### 2. Security Scan
- Enter directory to scan
- Click "Start Scan"
- Review detected PII and threats
- Check quarantine folder if needed

#### 3. Find Duplicates
- Enter directory path
- Click "Find Duplicates"
- View wasted space statistics
- Review duplicate groups

#### 4. Watch Folders
- Enter folder to watch
- Enter destination for organized files
- Click "Start Watching"
- Service runs in background

---

## Configuration Guide

### config.yaml Customization

#### Add Custom Category

```yaml
categories:
  MyDocuments:
    extensions: ['.xyz', '.abc']
    folder: 'MyDocuments'
    subcategories:
      ImportantDocs: ['important', 'urgent']
```

#### Add Document Type

```yaml
document_types:
  Personal:
    MyCustomType:
      keywords: ['keyword1', 'keyword2', 'specific phrase']
      folder: 'Personal/MyCustomType'
```

#### Custom Rename Pattern

```yaml
rename_patterns:
  my_document: 'MyDoc_{company}_{date}.pdf'
```

### .env Configuration

```env
# Enable dry run by default
DRY_RUN=True

# Increase workers for faster processing
MAX_WORKERS=8

# Enable OCR
USE_OCR=True
TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe

# Enable auto-rename
AUTO_RENAME=True

# Disable duplicate detection for speed
DETECT_DUPLICATES=False
```

---

## Best Practices

### 1. Always Test First

```bash
# Use dry-run before actual operation
python cli.py organize ~/Downloads ~/Organized --dry-run
```

### 2. Backup Important Data

```bash
# Enable backup in .env
CREATE_BACKUP=True
```

### 3. Review Logs

```bash
# Check for errors
tail -f logs/file_organizer_*.log

# Windows
Get-Content logs\file_organizer_*.log -Tail 50 -Wait
```

### 4. Incremental Organization

```bash
# Organize in stages
python cli.py organize ~/Downloads/2024-01 ~/Organized --report
python cli.py organize ~/Downloads/2024-02 ~/Organized --report
```

### 5. Regular Security Scans

```bash
# Schedule weekly scan
python cli.py security-scan ~/Documents --report
```

### 6. Monitor Watched Folders

```bash
# Use watch for automatic organization
python cli.py watch ~/Downloads --destination ~/Organized --smart
```

---

## Common Workflows

### Workflow 1: Clean Up Downloads

```bash
# Step 1: Find duplicates
python cli.py duplicates ~/Downloads

# Step 2: Remove duplicates
python cli.py duplicates ~/Downloads --remove

# Step 3: Security scan
python cli.py security-scan ~/Downloads

# Step 4: Organize
python cli.py organize ~/Downloads ~/Organized --report

# Step 5: Review report
open reports/file_organizer_report_*.html
```

### Workflow 2: Organize Work Documents

```bash
# Step 1: Smart classify documents
python cli.py smart-organize ~/Documents/Inbox ~/Documents/Organized --dry-run

# Step 2: Review changes
cat logs/file_organizer_*.log

# Step 3: Execute
python cli.py smart-organize ~/Documents/Inbox ~/Documents/Organized --report
```

### Workflow 3: Prepare Photos for Sharing

```bash
# Step 1: Find similar/duplicate photos
python cli.py duplicates ~/Pictures/Vacation --remove --dry-run

# Step 2: Check metadata
python cli.py metadata ~/Pictures/Vacation --images-only

# Step 3: Remove sensitive metadata (manual or tool)
# Step 4: Organize by date
python cli.py organize ~/Pictures/Vacation ~/Pictures/Organized
```

### Workflow 4: Continuous Organization

```bash
# Set up watcher
python cli.py watch ~/Downloads --destination ~/Organized --smart

# Run in background (Linux/Mac)
nohup python cli.py watch ~/Downloads --destination ~/Organized --smart &

# Run as service (Windows - Task Scheduler)
# Schedule: cli.py watch ~/Downloads --destination ~/Organized --smart
```

### Workflow 5: Monthly Cleanup

```bash
#!/bin/bash
# monthly_cleanup.sh

# Find and remove duplicates
python cli.py duplicates ~/Documents --remove

# Security scan
python cli.py security-scan ~/Documents --report

# Organize
python cli.py organize ~/Documents ~/Organized --report

# Extract metadata for archival
python cli.py metadata ~/Documents > metadata_backup.json
```

---

## Advanced Usage

### Batch Processing

```bash
# Process multiple directories
for dir in ~/Downloads ~/Desktop ~/Documents/Temp; do
    python cli.py organize "$dir" ~/Organized --report
done
```

### Scheduled Tasks

**Windows (Task Scheduler)**
```
Action: python
Arguments: C:\path\to\cli.py quick --downloads --desktop
Trigger: Daily at 2:00 AM
```

**Linux/Mac (cron)**
```bash
# Add to crontab
0 2 * * * /usr/bin/python3 /path/to/cli.py quick --downloads --desktop
```

### API Integration

```python
import requests

# Organize files via API
response = requests.post('http://localhost:8000/api/organize', json={
    'source_path': '/path/to/source',
    'destination_path': '/path/to/dest',
    'dry_run': False
})

print(response.json())
```

### Custom Scripts

```python
from src.organizer import FileOrganizer
from src.security import SecurityScanner

# Custom workflow
organizer = FileOrganizer('~/Downloads', '~/Organized')
stats = organizer.organize_all()

scanner = SecurityScanner()
security_report = scanner.scan_directory('~/Organized')

print(f"Organized: {stats['organized_files']} files")
print(f"Security: {security_report['files_with_pii']} files with PII")
```

---

## Performance Tips

1. **Use Parallel Processing** (default enabled)
2. **Adjust MAX_WORKERS** based on CPU cores
3. **Increase MAX_FILE_SIZE_MB** if scanning large files
4. **Disable OCR** if not needed (significant speedup)
5. **Use specific scan types** instead of full scans
6. **Process smaller batches** for very large directories

---

## Troubleshooting

### Problem: Organization too slow
```bash
# Solution: Increase workers
export MAX_WORKERS=8
python cli.py organize ~/Downloads ~/Organized
```

### Problem: Out of memory
```bash
# Solution: Reduce file size limit
export MAX_FILE_SIZE_MB=50
python cli.py organize ~/Downloads ~/Organized
```

### Problem: Files not categorized correctly
```bash
# Solution: Check and update config.yaml
nano config.yaml
# Add missing extensions or categories
```

---

## Tips & Tricks

1. **Use dry-run extensively** - Never skip testing
2. **Keep logs** - They're invaluable for debugging
3. **Customize config.yaml** - Make it work for your needs
4. **Use reports** - Track what changed
5. **Schedule regular cleanups** - Automation is key
6. **Watch critical folders** - Automatic organization saves time
7. **Back up before bulk operations** - Safety first

---

## Getting Help

- Check logs in `logs/` folder
- Review reports in `reports/` folder
- Run with `--help` flag for command info
- Check GitHub issues
- Read the source code (it's well documented!)

---

**Happy Organizing! 🗂️**

