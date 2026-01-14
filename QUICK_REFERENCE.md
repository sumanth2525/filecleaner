# ⚡ File Organizer Agent - Quick Reference Card

## 🚀 Installation (30 seconds)

```bash
# 1. Clone/Download project
# 2. Install dependencies
pip install -r requirements.txt

# 3. Setup config
cp .env.example .env

# 4. Run!
python quickstart.py
```

---

## 📝 Most Common Commands

```bash
# Organize Downloads
python cli.py quick --downloads

# Organize any folder
python cli.py organize <SOURCE> <DESTINATION>

# Find duplicates
python cli.py duplicates <DIRECTORY>

# Security scan
python cli.py security-scan <DIRECTORY>

# Launch web interface
python cli.py webui

# Watch folders (auto-organize)
python cli.py watch <FOLDER> --destination <DEST>
```

---

## 🎯 CLI Commands Cheat Sheet

| Command | Description | Example |
|---------|-------------|---------|
| `organize` | Organize files | `cli.py organize ~/Downloads ~/Organized` |
| `smart-organize` | AI classification | `cli.py smart-organize ~/Docs ~/Organized` |
| `duplicates` | Find duplicates | `cli.py duplicates ~/Pictures` |
| `security-scan` | PII & threats | `cli.py security-scan ~/Documents` |
| `metadata` | Extract metadata | `cli.py metadata ~/Pictures` |
| `quick` | Quick organize | `cli.py quick --downloads --desktop` |
| `watch` | Auto-organize | `cli.py watch ~/Downloads --destination ~/Organized` |
| `webui` | Launch web UI | `cli.py webui` |

---

## 🔧 Common Options

```bash
--dry-run          # Preview changes without moving files
--report           # Generate report after operation
--parallel         # Use parallel processing (default)
--no-parallel      # Disable parallel processing
--smart            # Use smart classification
--no-security      # Skip security scanning
--images-only      # Only process images
--remove           # Remove duplicates (with confirmation)
```

---

## 📁 Project Files

| File/Folder | Purpose |
|-------------|---------|
| `cli.py` | Command-line interface |
| `quickstart.py` | Interactive quick start |
| `config.yaml` | Configuration file |
| `.env` | Environment settings |
| `src/` | Core source code |
| `logs/` | Log files |
| `reports/` | Generated reports |
| `quarantine/` | Quarantined files |

---

## ⚙️ Configuration Quick Edit

```yaml
# config.yaml

# Add custom category
categories:
  MyFiles:
    extensions: ['.xyz', '.abc']
    folder: 'MyFiles'

# Add document type
document_types:
  Personal:
    MyDocs:
      keywords: ['important', 'urgent']
      folder: 'Personal/MyDocs'
```

---

## 🌐 Web Interface

```bash
# Start server
python cli.py webui

# Open browser
http://localhost:8000
```

---

## 📊 API Endpoints

```bash
POST /api/organize
POST /api/scan
POST /api/watch/start
POST /api/watch/stop/{id}
GET  /api/tasks/{id}
GET  /api/health
GET  /api/stats
```

---

## 🐛 Troubleshooting

### OCR not working?
```bash
# Install Tesseract
# Windows: https://github.com/UB-Mannheim/tesseract/wiki
# Mac: brew install tesseract
# Linux: apt-get install tesseract-ocr
```

### Slow performance?
```env
# Edit .env
MAX_WORKERS=8
MAX_FILE_SIZE_MB=50
```

### Permission errors?
```bash
# Run with appropriate permissions
# Or change destination folder
```

---

## 📖 Documentation

- **README.md** - Complete guide
- **USAGE.md** - Detailed examples
- **FEATURES_OVERVIEW.md** - All features
- **PROJECT_SUMMARY.md** - Project overview
- **CONTRIBUTING.md** - How to contribute

---

## 🎯 Common Workflows

### Daily Cleanup
```bash
python cli.py quick --downloads --desktop
```

### Weekly Duplicate Scan
```bash
python cli.py duplicates ~/Documents --remove
```

### Monthly Security Audit
```bash
python cli.py security-scan ~/Documents --report
```

### Continuous Organization
```bash
python cli.py watch ~/Downloads --destination ~/Organized --smart
```

---

## 💡 Pro Tips

1. **Always test with --dry-run first**
2. **Check logs/ folder for errors**
3. **Use reports/ for analysis**
4. **Customize config.yaml for your needs**
5. **Set up watch for automation**
6. **Regular security scans**
7. **Keep backups before bulk operations**

---

## 🎨 Feature Matrix

| Feature | Status |
|---------|--------|
| File Organization | ✅ |
| Smart Classification | ✅ |
| PII Detection | ✅ |
| Threat Scanning | ✅ |
| Duplicate Finder | ✅ |
| Metadata Extraction | ✅ |
| OCR | ✅ |
| Auto-Rename | ✅ |
| Folder Watching | ✅ |
| Reports (HTML/JSON/TXT) | ✅ |
| CLI Interface | ✅ |
| Web Interface | ✅ |
| API | ✅ |

---

## 🚨 Important Notes

- **Backup**: Always backup important files first
- **Test**: Use dry-run mode before real operations
- **Review**: Check logs after operations
- **Configure**: Customize config.yaml for your needs
- **Security**: Regular security scans recommended
- **Updates**: Check for updates regularly

---

## 📞 Getting Help

1. Check logs in `logs/` folder
2. Review documentation
3. Run commands with `--help`
4. Check GitHub issues
5. Read the source code

---

## ⚡ One-Liner Commands

```bash
# Organize Downloads now
python cli.py quick --downloads

# Find & remove all duplicates
python cli.py duplicates . --remove

# Full security scan with report
python cli.py security-scan . --report

# Watch Downloads forever
python cli.py watch ~/Downloads --destination ~/Organized --smart

# Launch web dashboard
python cli.py webui
```

---

<div align="center">

## 🎉 You're Ready!

**Choose your starting point:**

1. `python quickstart.py` - Interactive guide
2. `python cli.py quick --downloads` - Quick organize
3. `python cli.py webui` - Web interface
4. Read `USAGE.md` - Detailed guide

**Happy Organizing! 🗂️**

</div>

