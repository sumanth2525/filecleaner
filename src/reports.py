"""
Report Generation System
Generate HTML, PDF, and TXT reports for file organization activities
"""

import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
from jinja2 import Template
import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend
import matplotlib.pyplot as plt
import seaborn as sns

from src.config import config
from src.logger import logger
from src.utils import get_file_size_formatted, format_duration


class ReportGenerator:
    """Generate various report formats"""
    
    def __init__(self):
        self.reports_path = config.REPORTS_PATH
        self.reports_path.mkdir(parents=True, exist_ok=True)
    
    def generate_text_report(self, data: Dict[str, Any], filename: str = None) -> Path:
        """
        Generate plain text report
        
        Args:
            data: Report data
            filename: Output filename (auto-generated if None)
        
        Returns:
            Path to generated report
        """
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"file_organizer_report_{timestamp}.txt"
        
        report_path = self.reports_path / filename
        
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("FILE ORGANIZER REPORT\n")
                f.write("=" * 80 + "\n\n")
                
                # Report metadata
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Report Type: {data.get('report_type', 'General')}\n")
                f.write("\n" + "-" * 80 + "\n\n")
                
                # Organization statistics
                if 'organization_stats' in data:
                    self._write_organization_stats_txt(f, data['organization_stats'])
                
                # Duplicate analysis
                if 'duplicate_stats' in data:
                    self._write_duplicate_stats_txt(f, data['duplicate_stats'])
                
                # Security scan
                if 'security_stats' in data:
                    self._write_security_stats_txt(f, data['security_stats'])
                
                # Metadata analysis
                if 'metadata_stats' in data:
                    self._write_metadata_stats_txt(f, data['metadata_stats'])
                
                # Errors and warnings
                if 'errors' in data and data['errors']:
                    f.write("\n" + "=" * 80 + "\n")
                    f.write("ERRORS AND WARNINGS\n")
                    f.write("=" * 80 + "\n\n")
                    for error in data['errors']:
                        f.write(f"- {error}\n")
                
                f.write("\n" + "=" * 80 + "\n")
                f.write("END OF REPORT\n")
                f.write("=" * 80 + "\n")
            
            logger.info(f"Text report generated: {report_path}")
            return report_path
        
        except Exception as e:
            logger.error(f"Error generating text report: {e}")
            raise
    
    def _write_organization_stats_txt(self, f, stats: Dict[str, Any]) -> None:
        """Write organization statistics to text file"""
        f.write("ORGANIZATION STATISTICS\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total Files Scanned:     {stats.get('total_files', 0)}\n")
        f.write(f"Files Organized:         {stats.get('organized_files', 0)}\n")
        f.write(f"Files Skipped:           {stats.get('skipped_files', 0)}\n")
        f.write(f"Files Failed:            {stats.get('failed_files', 0)}\n")
        f.write(f"Total Size Processed:    {get_file_size_formatted(stats.get('total_size', 0))}\n")
        
        if 'start_time' in stats and 'end_time' in stats:
            duration = (stats['end_time'] - stats['start_time']).total_seconds()
            f.write(f"Processing Time:         {format_duration(duration)}\n")
        
        f.write("\nFiles by Category:\n")
        f.write("-" * 40 + "\n")
        
        categories = stats.get('categories', {})
        for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
            f.write(f"  {category:<30} {count:>6} files\n")
        
        f.write("\n")
    
    def _write_duplicate_stats_txt(self, f, stats: Dict[str, Any]) -> None:
        """Write duplicate statistics to text file"""
        f.write("DUPLICATE FILE ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total Files Analyzed:    {stats.get('total_files', 0)}\n")
        f.write(f"Duplicate Groups Found:  {len(stats.get('duplicate_groups', []))}\n")
        f.write(f"Total Duplicates:        {stats.get('total_duplicates', 0)}\n")
        f.write(f"Wasted Space:            {stats.get('wasted_space_formatted', '0 B')}\n")
        
        duplicate_groups = stats.get('duplicate_groups', [])
        if duplicate_groups:
            f.write("\nTop 10 Duplicate Groups:\n")
            f.write("-" * 80 + "\n")
            
            sorted_groups = sorted(duplicate_groups, 
                                 key=lambda x: x.get('wasted_space', 0), 
                                 reverse=True)[:10]
            
            for i, group in enumerate(sorted_groups, 1):
                f.write(f"\n{i}. Original: {Path(group['original']).name}\n")
                f.write(f"   Duplicates: {group['count']}\n")
                f.write(f"   Wasted: {group.get('wasted_space_formatted', '0 B')}\n")
        
        f.write("\n")
    
    def _write_security_stats_txt(self, f, stats: Dict[str, Any]) -> None:
        """Write security statistics to text file"""
        f.write("SECURITY SCAN RESULTS\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total Files Scanned:     {stats.get('total_files', 0)}\n")
        f.write(f"Files with PII:          {stats.get('files_with_pii', 0)}\n")
        f.write(f"Files with Threats:      {stats.get('files_with_threats', 0)}\n")
        f.write(f"High Risk Files:         {stats.get('high_risk_files', 0)}\n")
        f.write(f"Quarantined Files:       {stats.get('quarantined_files', 0)}\n")
        
        if stats.get('high_risk_files', 0) > 0:
            f.write("\nHigh Risk Files:\n")
            f.write("-" * 80 + "\n")
            
            for detail in stats.get('details', [])[:20]:  # Limit to 20
                f.write(f"\n  File: {Path(detail['file']).name}\n")
                f.write(f"  Risk Level: {detail['risk_level']}\n")
                
                if detail.get('pii_scan', {}).get('pii_found'):
                    pii_types = detail['pii_scan']['findings'].get('pii_types', [])
                    f.write(f"  PII Types: {', '.join(pii_types)}\n")
                
                if detail.get('threat_scan', {}).get('is_threat'):
                    threats = detail['threat_scan'].get('threats', [])
                    f.write(f"  Threats: {len(threats)}\n")
        
        f.write("\n")
    
    def _write_metadata_stats_txt(self, f, stats: List[Dict[str, Any]]) -> None:
        """Write metadata statistics to text file"""
        f.write("METADATA ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total Files with Metadata: {len(stats)}\n\n")
        
        # Count files with GPS data
        gps_count = sum(1 for m in stats if m.get('location'))
        f.write(f"Files with GPS Location:   {gps_count}\n")
        
        # Count files with author info
        author_count = sum(1 for m in stats if m.get('author') or m.get('creator'))
        f.write(f"Files with Author Info:    {author_count}\n")
        
        f.write("\n")
    
    def generate_html_report(self, data: Dict[str, Any], filename: str = None) -> Path:
        """
        Generate HTML report
        
        Args:
            data: Report data
            filename: Output filename (auto-generated if None)
        
        Returns:
            Path to generated report
        """
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"file_organizer_report_{timestamp}.html"
        
        report_path = self.reports_path / filename
        
        html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>File Organizer Report</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 30px;
        }
        h2 {
            color: #34495e;
            margin-top: 30px;
            margin-bottom: 15px;
            padding-bottom: 5px;
            border-bottom: 2px solid #ecf0f1;
        }
        .meta {
            background: #ecf0f1;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 30px;
        }
        .meta p { margin: 5px 0; }
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }
        .stat-card.success { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
        .stat-card.warning { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }
        .stat-card.info { background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); }
        .stat-card .number {
            font-size: 36px;
            font-weight: bold;
            margin: 10px 0;
        }
        .stat-card .label {
            font-size: 14px;
            opacity: 0.9;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background: #34495e;
            color: white;
            font-weight: 600;
        }
        tr:hover { background: #f5f5f5; }
        .alert {
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
            border-left: 4px solid #e74c3c;
            background: #fadbd8;
        }
        .alert.success {
            border-color: #27ae60;
            background: #d5f4e6;
        }
        .footer {
            text-align: center;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ecf0f1;
            color: #7f8c8d;
        }
        .chart {
            margin: 30px 0;
            text-align: center;
        }
        .chart img {
            max-width: 100%;
            height: auto;
            border-radius: 5px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>📁 File Organizer Report</h1>
        
        <div class="meta">
            <p><strong>Generated:</strong> {{ generated_time }}</p>
            <p><strong>Report Type:</strong> {{ report_type }}</p>
        </div>
        
        {% if organization_stats %}
        <h2>📊 Organization Statistics</h2>
        <div class="stats">
            <div class="stat-card">
                <div class="label">Total Files</div>
                <div class="number">{{ organization_stats.total_files }}</div>
            </div>
            <div class="stat-card success">
                <div class="label">Organized</div>
                <div class="number">{{ organization_stats.organized_files }}</div>
            </div>
            <div class="stat-card warning">
                <div class="label">Skipped</div>
                <div class="number">{{ organization_stats.skipped_files }}</div>
            </div>
            <div class="stat-card info">
                <div class="label">Failed</div>
                <div class="number">{{ organization_stats.failed_files }}</div>
            </div>
        </div>
        
        {% if organization_stats.categories %}
        <h3>Files by Category</h3>
        <table>
            <thead>
                <tr>
                    <th>Category</th>
                    <th>File Count</th>
                    <th>Percentage</th>
                </tr>
            </thead>
            <tbody>
                {% for category, count in categories_sorted %}
                <tr>
                    <td>{{ category }}</td>
                    <td>{{ count }}</td>
                    <td>{{ "%.1f"|format((count / organization_stats.total_files * 100) if organization_stats.total_files > 0 else 0) }}%</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% endif %}
        {% endif %}
        
        {% if duplicate_stats %}
        <h2>🔄 Duplicate File Analysis</h2>
        <div class="stats">
            <div class="stat-card">
                <div class="label">Files Analyzed</div>
                <div class="number">{{ duplicate_stats.total_files }}</div>
            </div>
            <div class="stat-card warning">
                <div class="label">Duplicate Groups</div>
                <div class="number">{{ duplicate_stats.duplicate_groups|length }}</div>
            </div>
            <div class="stat-card info">
                <div class="label">Total Duplicates</div>
                <div class="number">{{ duplicate_stats.total_duplicates }}</div>
            </div>
            <div class="stat-card warning">
                <div class="label">Wasted Space</div>
                <div class="number" style="font-size: 24px;">{{ duplicate_stats.wasted_space_formatted }}</div>
            </div>
        </div>
        {% endif %}
        
        {% if security_stats %}
        <h2>🔒 Security Scan Results</h2>
        {% if security_stats.high_risk_files > 0 %}
        <div class="alert">
            <strong>⚠️ Warning:</strong> {{ security_stats.high_risk_files }} high-risk files detected!
        </div>
        {% else %}
        <div class="alert success">
            <strong>✓ All Clear:</strong> No high-risk files detected.
        </div>
        {% endif %}
        
        <div class="stats">
            <div class="stat-card">
                <div class="label">Files Scanned</div>
                <div class="number">{{ security_stats.total_files }}</div>
            </div>
            <div class="stat-card warning">
                <div class="label">Files with PII</div>
                <div class="number">{{ security_stats.files_with_pii }}</div>
            </div>
            <div class="stat-card warning">
                <div class="label">Threats Detected</div>
                <div class="number">{{ security_stats.files_with_threats }}</div>
            </div>
            <div class="stat-card info">
                <div class="label">Quarantined</div>
                <div class="number">{{ security_stats.quarantined_files }}</div>
            </div>
        </div>
        {% endif %}
        
        {% if errors %}
        <h2>⚠️ Errors and Warnings</h2>
        <div class="alert">
            <ul>
                {% for error in errors[:10] %}
                <li>{{ error }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        <div class="footer">
            <p>Generated by File Organizer Agent v{{ version }}</p>
            <p>{{ generated_time }}</p>
        </div>
    </div>
</body>
</html>
        """
        
        try:
            template = Template(html_template)
            
            # Prepare data
            org_stats = data.get('organization_stats', {})
            categories = org_stats.get('categories', {})
            categories_sorted = sorted(categories.items(), key=lambda x: x[1], reverse=True)
            
            html_content = template.render(
                generated_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                report_type=data.get('report_type', 'General'),
                organization_stats=org_stats,
                categories_sorted=categories_sorted,
                duplicate_stats=data.get('duplicate_stats'),
                security_stats=data.get('security_stats'),
                errors=data.get('errors', []),
                version=config.APP_VERSION
            )
            
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"HTML report generated: {report_path}")
            return report_path
        
        except Exception as e:
            logger.error(f"Error generating HTML report: {e}")
            raise
    
    def generate_json_report(self, data: Dict[str, Any], filename: str = None) -> Path:
        """
        Generate JSON report
        
        Args:
            data: Report data
            filename: Output filename
        
        Returns:
            Path to generated report
        """
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"file_organizer_report_{timestamp}.json"
        
        report_path = self.reports_path / filename
        
        try:
            # Convert datetime objects to strings
            def convert_datetime(obj):
                if isinstance(obj, datetime):
                    return obj.isoformat()
                elif isinstance(obj, dict):
                    return {k: convert_datetime(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_datetime(item) for item in obj]
                return obj
            
            data_converted = convert_datetime(data)
            
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(data_converted, f, indent=2, ensure_ascii=False)
            
            logger.info(f"JSON report generated: {report_path}")
            return report_path
        
        except Exception as e:
            logger.error(f"Error generating JSON report: {e}")
            raise
    
    def generate_chart(self, data: Dict[str, Any], chart_type: str = 'categories') -> Path:
        """
        Generate chart visualization
        
        Args:
            data: Report data
            chart_type: Type of chart (categories, duplicates, security)
        
        Returns:
            Path to generated chart image
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        chart_path = self.reports_path / f"chart_{chart_type}_{timestamp}.png"
        
        try:
            sns.set_style("whitegrid")
            
            if chart_type == 'categories' and 'organization_stats' in data:
                categories = data['organization_stats'].get('categories', {})
                
                if categories:
                    fig, ax = plt.subplots(figsize=(10, 6))
                    
                    # Sort categories by count
                    sorted_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
                    names = [c[0] for c in sorted_cats]
                    values = [c[1] for c in sorted_cats]
                    
                    ax.barh(names, values, color=sns.color_palette("viridis", len(names)))
                    ax.set_xlabel('Number of Files')
                    ax.set_title('Files by Category')
                    
                    plt.tight_layout()
                    plt.savefig(chart_path, dpi=150, bbox_inches='tight')
                    plt.close()
            
            logger.info(f"Chart generated: {chart_path}")
            return chart_path
        
        except Exception as e:
            logger.error(f"Error generating chart: {e}")
            raise
    
    def generate_full_report(self, data: Dict[str, Any], formats: List[str] = None) -> Dict[str, Path]:
        """
        Generate reports in multiple formats
        
        Args:
            data: Report data
            formats: List of formats ['txt', 'html', 'json']
        
        Returns:
            Dictionary mapping format to file path
        """
        if formats is None:
            formats = ['txt', 'html', 'json']
        
        reports = {}
        
        if 'txt' in formats:
            reports['txt'] = self.generate_text_report(data)
        
        if 'html' in formats:
            reports['html'] = self.generate_html_report(data)
        
        if 'json' in formats:
            reports['json'] = self.generate_json_report(data)
        
        logger.info(f"Generated {len(reports)} reports: {', '.join(formats)}")
        
        return reports

