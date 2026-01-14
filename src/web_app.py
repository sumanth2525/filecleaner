"""
FastAPI Web Interface for File Organizer Agent
Modern web dashboard for file organization
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from pathlib import Path
import asyncio
from datetime import datetime

from src.config import config
from src.organizer import FileOrganizer
from src.classifier import SmartOrganizer
from src.security import SecurityScanner
from src.duplicates import DuplicateFinder
from src.metadata import MetadataExtractor
from src.reports import ReportGenerator
from src.watcher import FileWatcher
from src.logger import logger

# Create FastAPI app
app = FastAPI(
    title="File Organizer Agent",
    description="Advanced file organization, classification, and security scanning system",
    version=config.APP_VERSION
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
active_tasks: Dict[str, Dict[str, Any]] = {}
active_watchers: Dict[str, FileWatcher] = {}


# Pydantic models
class OrganizeRequest(BaseModel):
    source_path: str
    destination_path: str
    dry_run: bool = False
    use_smart_classification: bool = False


class ScanRequest(BaseModel):
    directory: str
    scan_type: str = "security"  # security, duplicates, metadata


class WatcherRequest(BaseModel):
    watch_paths: List[str]
    destination_path: str
    use_smart_classification: bool = False
    scan_security: bool = True


class TaskResponse(BaseModel):
    task_id: str
    status: str
    progress: float
    message: str
    result: Optional[Dict[str, Any]] = None


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main web interface"""
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>File Organizer Agent</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        header {
            background: white;
            border-radius: 15px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        h1 {
            color: #667eea;
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .subtitle {
            color: #666;
            font-size: 1.1em;
        }
        
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .card {
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 40px rgba(0,0,0,0.3);
        }
        
        .card h2 {
            color: #333;
            margin-bottom: 15px;
            font-size: 1.5em;
        }
        
        .card p {
            color: #666;
            line-height: 1.6;
            margin-bottom: 20px;
        }
        
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 12px 30px;
            border-radius: 8px;
            font-size: 1em;
            cursor: pointer;
            transition: opacity 0.3s ease;
        }
        
        button:hover {
            opacity: 0.9;
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        label {
            display: block;
            color: #333;
            margin-bottom: 8px;
            font-weight: 600;
        }
        
        input[type="text"] {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 1em;
            transition: border-color 0.3s ease;
        }
        
        input[type="text"]:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .status {
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-top: 30px;
        }
        
        .status h2 {
            color: #333;
            margin-bottom: 20px;
        }
        
        #taskStatus {
            color: #666;
            font-size: 1.1em;
        }
        
        .feature-list {
            list-style: none;
            padding: 0;
        }
        
        .feature-list li {
            padding: 10px 0;
            color: #666;
            border-bottom: 1px solid #f0f0f0;
        }
        
        .feature-list li:last-child {
            border-bottom: none;
        }
        
        .feature-list li:before {
            content: "✓ ";
            color: #667eea;
            font-weight: bold;
            margin-right: 10px;
        }
        
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }
        
        .stat-box {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
        }
        
        .stat-box .number {
            font-size: 2em;
            font-weight: bold;
        }
        
        .stat-box .label {
            font-size: 0.9em;
            opacity: 0.9;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🗂️ File Organizer Agent</h1>
            <p class="subtitle">Advanced file organization, classification, and security scanning system</p>
        </header>
        
        <div class="grid">
            <div class="card">
                <h2>📁 Organize Files</h2>
                <p>Automatically categorize and organize your files into a clean folder structure.</p>
                <div class="form-group">
                    <label>Source Path</label>
                    <input type="text" id="sourcePath" placeholder="C:\\Users\\YourName\\Downloads">
                </div>
                <div class="form-group">
                    <label>Destination Path</label>
                    <input type="text" id="destPath" placeholder="C:\\Users\\YourName\\Organized">
                </div>
                <button onclick="organizeFiles()">Organize Now</button>
            </div>
            
            <div class="card">
                <h2>🔍 Security Scan</h2>
                <p>Scan for PII, sensitive data, and security threats in your files.</p>
                <div class="form-group">
                    <label>Directory to Scan</label>
                    <input type="text" id="scanPath" placeholder="C:\\Users\\YourName\\Documents">
                </div>
                <button onclick="securityScan()">Start Scan</button>
            </div>
            
            <div class="card">
                <h2>🔄 Find Duplicates</h2>
                <p>Discover duplicate files and free up wasted storage space.</p>
                <div class="form-group">
                    <label>Directory to Check</label>
                    <input type="text" id="dupPath" placeholder="C:\\Users\\YourName\\Pictures">
                </div>
                <button onclick="findDuplicates()">Find Duplicates</button>
            </div>
            
            <div class="card">
                <h2>👁️ Watch Folders</h2>
                <p>Automatically organize new files as they appear in watched folders.</p>
                <div class="form-group">
                    <label>Folder to Watch</label>
                    <input type="text" id="watchPath" placeholder="C:\\Users\\YourName\\Downloads">
                </div>
                <div class="form-group">
                    <label>Destination</label>
                    <input type="text" id="watchDest" placeholder="C:\\Users\\YourName\\Organized">
                </div>
                <button onclick="startWatcher()">Start Watching</button>
            </div>
        </div>
        
        <div class="card">
            <h2>✨ Features</h2>
            <ul class="feature-list">
                <li>Smart file categorization by type and content</li>
                <li>AI-powered document classification (invoices, receipts, etc.)</li>
                <li>PII detection and security threat scanning</li>
                <li>Duplicate file finder with image similarity</li>
                <li>EXIF metadata extraction and analysis</li>
                <li>OCR text extraction from images and PDFs</li>
                <li>Intelligent auto-rename based on content</li>
                <li>Real-time folder monitoring</li>
                <li>Comprehensive HTML/PDF/JSON reports</li>
            </ul>
        </div>
        
        <div class="status" id="statusPanel" style="display: none;">
            <h2>Status</h2>
            <div id="taskStatus">Ready</div>
            <div class="stats" id="statsPanel" style="display: none;"></div>
        </div>
    </div>
    
    <script>
        async function organizeFiles() {
            const source = document.getElementById('sourcePath').value;
            const dest = document.getElementById('destPath').value;
            
            if (!source || !dest) {
                alert('Please fill in both source and destination paths');
                return;
            }
            
            showStatus('Starting file organization...');
            
            try {
                const response = await fetch('/api/organize', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        source_path: source,
                        destination_path: dest,
                        dry_run: false,
                        use_smart_classification: false
                    })
                });
                
                const data = await response.json();
                showStatus('Organization complete!');
                displayStats(data.result);
            } catch (error) {
                showStatus('Error: ' + error.message);
            }
        }
        
        async function securityScan() {
            const path = document.getElementById('scanPath').value;
            
            if (!path) {
                alert('Please enter a directory path');
                return;
            }
            
            showStatus('Starting security scan...');
            
            try {
                const response = await fetch('/api/scan', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        directory: path,
                        scan_type: 'security'
                    })
                });
                
                const data = await response.json();
                showStatus('Security scan complete!');
                displayStats(data.result);
            } catch (error) {
                showStatus('Error: ' + error.message);
            }
        }
        
        async function findDuplicates() {
            const path = document.getElementById('dupPath').value;
            
            if (!path) {
                alert('Please enter a directory path');
                return;
            }
            
            showStatus('Finding duplicates...');
            
            try {
                const response = await fetch('/api/scan', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        directory: path,
                        scan_type: 'duplicates'
                    })
                });
                
                const data = await response.json();
                showStatus('Duplicate scan complete!');
                displayStats(data.result);
            } catch (error) {
                showStatus('Error: ' + error.message);
            }
        }
        
        async function startWatcher() {
            const watchPath = document.getElementById('watchPath').value;
            const destPath = document.getElementById('watchDest').value;
            
            if (!watchPath || !destPath) {
                alert('Please fill in both watch and destination paths');
                return;
            }
            
            showStatus('Starting file watcher...');
            
            try {
                const response = await fetch('/api/watch/start', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        watch_paths: [watchPath],
                        destination_path: destPath,
                        use_smart_classification: false,
                        scan_security: true
                    })
                });
                
                const data = await response.json();
                showStatus('File watcher started successfully!');
            } catch (error) {
                showStatus('Error: ' + error.message);
            }
        }
        
        function showStatus(message) {
            const panel = document.getElementById('statusPanel');
            const status = document.getElementById('taskStatus');
            panel.style.display = 'block';
            status.textContent = message;
        }
        
        function displayStats(stats) {
            const statsPanel = document.getElementById('statsPanel');
            statsPanel.innerHTML = '';
            
            if (!stats) return;
            
            // Display key statistics
            const keys = Object.keys(stats).slice(0, 6);
            
            keys.forEach(key => {
                const value = stats[key];
                if (typeof value === 'number' || typeof value === 'string') {
                    const statBox = document.createElement('div');
                    statBox.className = 'stat-box';
                    statBox.innerHTML = `
                        <div class="number">${value}</div>
                        <div class="label">${key.replace(/_/g, ' ').toUpperCase()}</div>
                    `;
                    statsPanel.appendChild(statBox);
                }
            });
            
            statsPanel.style.display = 'grid';
        }
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)


@app.post("/api/organize")
async def organize_files(request: OrganizeRequest, background_tasks: BackgroundTasks):
    """Organize files endpoint"""
    try:
        source = Path(request.source_path)
        destination = Path(request.destination_path)
        
        if not source.exists():
            raise HTTPException(status_code=400, detail="Source path does not exist")
        
        # Create task
        task_id = f"organize_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        active_tasks[task_id] = {
            'status': 'running',
            'progress': 0,
            'message': 'Starting organization...'
        }
        
        # Run organization
        if request.use_smart_classification:
            organizer = SmartOrganizer(
                str(source),
                str(destination),
                dry_run=request.dry_run
            )
            result = organizer.organize_documents()
        else:
            organizer = FileOrganizer(
                str(source),
                str(destination),
                dry_run=request.dry_run
            )
            result = organizer.organize_all()
        
        active_tasks[task_id] = {
            'status': 'completed',
            'progress': 100,
            'message': 'Organization complete',
            'result': result
        }
        
        return TaskResponse(
            task_id=task_id,
            status='completed',
            progress=100,
            message='Organization complete',
            result=result
        )
    
    except Exception as e:
        logger.error(f"Error in organize endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/scan")
async def scan_directory(request: ScanRequest):
    """Scan directory endpoint"""
    try:
        directory = Path(request.directory)
        
        if not directory.exists():
            raise HTTPException(status_code=400, detail="Directory does not exist")
        
        result = {}
        
        if request.scan_type == "security":
            scanner = SecurityScanner()
            result = scanner.scan_directory(directory)
        
        elif request.scan_type == "duplicates":
            finder = DuplicateFinder()
            result = finder.find_duplicates(directory)
        
        elif request.scan_type == "metadata":
            extractor = MetadataExtractor()
            metadata_list = extractor.scan_directory_metadata(directory)
            result = {
                'total_files': len(metadata_list),
                'metadata': metadata_list[:100]  # Limit to 100
            }
        
        else:
            raise HTTPException(status_code=400, detail="Invalid scan type")
        
        return JSONResponse(content={'success': True, 'result': result})
    
    except Exception as e:
        logger.error(f"Error in scan endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/watch/start")
async def start_watcher(request: WatcherRequest):
    """Start file watcher"""
    try:
        watcher_id = f"watcher_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        watcher = FileWatcher(
            request.watch_paths,
            request.destination_path,
            use_smart_classification=request.use_smart_classification,
            scan_security=request.scan_security
        )
        
        watcher.start()
        active_watchers[watcher_id] = watcher
        
        return JSONResponse(content={
            'success': True,
            'watcher_id': watcher_id,
            'message': 'Watcher started successfully'
        })
    
    except Exception as e:
        logger.error(f"Error starting watcher: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/watch/stop/{watcher_id}")
async def stop_watcher(watcher_id: str):
    """Stop file watcher"""
    try:
        if watcher_id not in active_watchers:
            raise HTTPException(status_code=404, detail="Watcher not found")
        
        watcher = active_watchers[watcher_id]
        watcher.stop()
        del active_watchers[watcher_id]
        
        return JSONResponse(content={
            'success': True,
            'message': 'Watcher stopped successfully'
        })
    
    except Exception as e:
        logger.error(f"Error stopping watcher: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tasks/{task_id}")
async def get_task_status(task_id: str):
    """Get task status"""
    if task_id not in active_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = active_tasks[task_id]
    return TaskResponse(
        task_id=task_id,
        status=task['status'],
        progress=task['progress'],
        message=task['message'],
        result=task.get('result')
    )


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        'status': 'healthy',
        'version': config.APP_VERSION,
        'active_tasks': len(active_tasks),
        'active_watchers': len(active_watchers)
    }


@app.get("/api/stats")
async def get_stats():
    """Get system statistics"""
    return {
        'active_tasks': len(active_tasks),
        'active_watchers': len(active_watchers),
        'watcher_ids': list(active_watchers.keys())
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.WEB_HOST, port=config.WEB_PORT)

