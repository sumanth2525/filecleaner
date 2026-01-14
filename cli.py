#!/usr/bin/env python3
"""
File Organizer Agent - CLI Interface
Command-line interface with rich formatting
"""

import click
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.panel import Panel
from rich.tree import Tree
from rich import print as rprint
from rich.prompt import Confirm

from src.config import config
from src.organizer import FileOrganizer, QuickOrganizer
from src.classifier import SmartOrganizer
from src.security import SecurityScanner
from src.duplicates import DuplicateFinder
from src.metadata import MetadataExtractor
from src.reports import ReportGenerator
from src.renamer import SmartRenamer
from src.watcher import run_watcher_daemon
from src.logger import logger
from src.utils import get_file_size_formatted

console = Console()


@click.group()
@click.version_option(version=config.APP_VERSION, prog_name=config.APP_NAME)
def cli():
    """
    🗂️  File Organizer Agent - Advanced File Management System
    
    Automatically organize, classify, and secure your files with AI-powered intelligence.
    """
    pass


@cli.command()
@click.argument('source', type=click.Path(exists=True))
@click.argument('destination', type=click.Path())
@click.option('--dry-run', is_flag=True, help='Simulate organization without moving files')
@click.option('--parallel/--no-parallel', default=True, help='Use parallel processing')
@click.option('--report', is_flag=True, help='Generate report after organization')
def organize(source, destination, dry_run, parallel, report):
    """
    Organize files from SOURCE to DESTINATION folder
    
    Example: file-organizer organize ~/Downloads ~/Documents/Organized
    """
    console.print(Panel.fit(
        f"[bold cyan]File Organization[/bold cyan]\n"
        f"Source: {source}\n"
        f"Destination: {destination}\n"
        f"Mode: {'DRY RUN' if dry_run else 'LIVE'}",
        border_style="cyan"
    ))
    
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            
            task = progress.add_task("[cyan]Organizing files...", total=100)
            
            organizer = FileOrganizer(source, destination, dry_run=dry_run)
            
            progress.update(task, advance=30)
            stats = organizer.organize_all(parallel=parallel)
            progress.update(task, advance=70)
        
        # Display results
        display_organization_results(stats)
        
        # Generate report if requested
        if report:
            console.print("\n[cyan]Generating report...[/cyan]")
            report_gen = ReportGenerator()
            report_data = {'organization_stats': stats, 'report_type': 'Organization'}
            reports = report_gen.generate_full_report(report_data)
            
            console.print(f"[green]✓[/green] Reports generated:")
            for fmt, path in reports.items():
                console.print(f"  • {fmt.upper()}: {path}")
    
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        logger.error(f"Organization error: {e}")
        raise click.Abort()


@cli.command()
@click.argument('source', type=click.Path(exists=True))
@click.argument('destination', type=click.Path())
@click.option('--dry-run', is_flag=True, help='Simulate organization')
def smart_organize(source, destination, dry_run):
    """
    Smart organize with document classification
    
    Automatically classifies documents (invoices, receipts, etc.) and organizes them.
    """
    console.print(Panel.fit(
        f"[bold magenta]Smart Document Organization[/bold magenta]\n"
        f"Source: {source}\n"
        f"Destination: {destination}",
        border_style="magenta"
    ))
    
    try:
        with console.status("[bold magenta]Classifying documents..."):
            organizer = SmartOrganizer(source, destination, dry_run=dry_run)
            stats = organizer.organize_documents()
        
        # Display results
        table = Table(title="Smart Organization Results", show_header=True, header_style="bold magenta")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right", style="green")
        
        table.add_row("Total Documents", str(stats['total_docs']))
        table.add_row("Classified", str(stats['classified_docs']))
        table.add_row("Unclassified", str(stats['unclassified_docs']))
        
        console.print(table)
        
        if stats['classifications']:
            console.print("\n[bold]Classifications:[/bold]")
            for category, count in stats['classifications'].items():
                console.print(f"  • {category}: {count} files")
    
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.argument('directory', type=click.Path(exists=True))
@click.option('--remove', is_flag=True, help='Remove duplicates (with confirmation)')
@click.option('--dry-run', is_flag=True, help='Simulate removal')
def duplicates(directory, remove, dry_run):
    """
    Find and optionally remove duplicate files
    
    Example: file-organizer duplicates ~/Downloads --remove
    """
    console.print(Panel.fit(
        f"[bold yellow]Duplicate File Scanner[/bold yellow]\n"
        f"Directory: {directory}",
        border_style="yellow"
    ))
    
    try:
        with console.status("[bold yellow]Scanning for duplicates..."):
            finder = DuplicateFinder()
            summary = finder.find_duplicates(Path(directory))
        
        # Display results
        table = Table(title="Duplicate Scan Results", show_header=True, header_style="bold yellow")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right", style="yellow")
        
        table.add_row("Total Files", str(summary['total_files']))
        table.add_row("Duplicate Groups", str(len(summary['duplicate_groups'])))
        table.add_row("Total Duplicates", str(summary['total_duplicates']))
        table.add_row("Wasted Space", summary['wasted_space_formatted'])
        
        console.print(table)
        
        # Show top duplicates
        if summary['duplicate_groups']:
            console.print("\n[bold]Top 5 Duplicate Groups:[/bold]")
            sorted_groups = sorted(summary['duplicate_groups'], 
                                 key=lambda x: x.get('wasted_space', 0), 
                                 reverse=True)[:5]
            
            for i, group in enumerate(sorted_groups, 1):
                console.print(f"\n{i}. [cyan]{Path(group['original']).name}[/cyan]")
                console.print(f"   Duplicates: {group['count']}")
                console.print(f"   Wasted: {group.get('wasted_space_formatted', '0 B')}")
        
        # Remove duplicates if requested
        if remove and summary['duplicate_groups']:
            if not dry_run:
                if not Confirm.ask("\n[yellow]Are you sure you want to remove duplicates?[/yellow]"):
                    console.print("[yellow]Cancelled.[/yellow]")
                    return
            
            with console.status("[bold red]Removing duplicates..."):
                removal_stats = finder.remove_duplicates(summary, dry_run=dry_run)
            
            console.print(f"\n[green]✓[/green] Removed {removal_stats['files_removed']} duplicates")
            console.print(f"[green]✓[/green] Freed {removal_stats['space_freed_formatted']}")
    
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.argument('directory', type=click.Path(exists=True))
@click.option('--report', is_flag=True, help='Generate security report')
def security_scan(directory, report):
    """
    Scan directory for PII and security threats
    
    Example: file-organizer security-scan ~/Documents
    """
    console.print(Panel.fit(
        f"[bold red]Security Scanner[/bold red]\n"
        f"Directory: {directory}",
        border_style="red"
    ))
    
    try:
        with console.status("[bold red]Scanning for security threats..."):
            scanner = SecurityScanner()
            summary = scanner.scan_directory(Path(directory))
        
        # Display results
        table = Table(title="Security Scan Results", show_header=True, header_style="bold red")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        
        table.add_row("Total Files", str(summary['total_files']))
        table.add_row("Files with PII", str(summary['files_with_pii']), style="yellow")
        table.add_row("Threats Detected", str(summary['files_with_threats']), style="red")
        table.add_row("High Risk Files", str(summary['high_risk_files']), style="red bold")
        table.add_row("Quarantined", str(summary['quarantined_files']), style="green")
        
        console.print(table)
        
        if summary['high_risk_files'] > 0:
            console.print("\n[bold red]⚠️  High Risk Files Detected![/bold red]")
            console.print(f"Check quarantine folder: {config.QUARANTINE_PATH}")
        else:
            console.print("\n[bold green]✓ All Clear - No high-risk files detected[/bold green]")
        
        # Generate report if requested
        if report:
            console.print("\n[cyan]Generating security report...[/cyan]")
            report_gen = ReportGenerator()
            report_data = {'security_stats': summary, 'report_type': 'Security Scan'}
            reports = report_gen.generate_full_report(report_data)
            
            console.print(f"[green]✓[/green] Reports generated:")
            for fmt, path in reports.items():
                console.print(f"  • {fmt.upper()}: {path}")
    
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.argument('directory', type=click.Path(exists=True))
@click.option('--images-only', is_flag=True, help='Extract metadata from images only')
def metadata(directory, images_only):
    """
    Extract and analyze file metadata
    
    Example: file-organizer metadata ~/Pictures --images-only
    """
    console.print(Panel.fit(
        f"[bold blue]Metadata Extractor[/bold blue]\n"
        f"Directory: {directory}",
        border_style="blue"
    ))
    
    try:
        with console.status("[bold blue]Extracting metadata..."):
            extractor = MetadataExtractor()
            
            if images_only:
                extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']
            else:
                extensions = None
            
            metadata_list = extractor.scan_directory_metadata(Path(directory), extensions)
        
        console.print(f"\n[green]✓[/green] Extracted metadata from {len(metadata_list)} files")
        
        # Count sensitive metadata
        sensitive_count = 0
        for metadata in metadata_list:
            sensitivity = extractor.check_sensitive_metadata(metadata)
            if sensitivity['has_sensitive_data']:
                sensitive_count += 1
        
        if sensitive_count > 0:
            console.print(f"[yellow]⚠️  {sensitive_count} files contain sensitive metadata[/yellow]")
            console.print("[yellow]Consider removing metadata before sharing these files[/yellow]")
        else:
            console.print("[green]✓ No sensitive metadata detected[/green]")
    
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.option('--downloads', is_flag=True, help='Organize Downloads folder')
@click.option('--desktop', is_flag=True, help='Organize Desktop folder')
@click.option('--dry-run', is_flag=True, help='Simulate organization')
def quick(downloads, desktop, dry_run):
    """
    Quick organize common folders
    
    Example: file-organizer quick --downloads --desktop
    """
    if not downloads and not desktop:
        console.print("[yellow]Please specify --downloads or --desktop[/yellow]")
        return
    
    try:
        if downloads:
            console.print("[cyan]Organizing Downloads folder...[/cyan]")
            stats = QuickOrganizer.organize_downloads(dry_run=dry_run)
            display_organization_results(stats)
        
        if desktop:
            console.print("\n[cyan]Organizing Desktop folder...[/cyan]")
            stats = QuickOrganizer.organize_desktop(dry_run=dry_run)
            display_organization_results(stats)
        
        console.print("\n[green]✓ Quick organization complete![/green]")
    
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.argument('watch_paths', nargs=-1, type=click.Path(exists=True), required=True)
@click.argument('destination', type=click.Path())
@click.option('--smart', is_flag=True, help='Use smart document classification')
@click.option('--no-security', is_flag=True, help='Disable security scanning')
def watch(watch_paths, destination, smart, no_security):
    """
    Watch folders and auto-organize new files
    
    Example: file-organizer watch ~/Downloads ~/Desktop --destination ~/Organized
    """
    console.print(Panel.fit(
        f"[bold green]File Watcher Service[/bold green]\n"
        f"Watching: {', '.join(watch_paths)}\n"
        f"Destination: {destination}\n"
        f"Smart Classification: {'Yes' if smart else 'No'}\n"
        f"Security Scan: {'No' if no_security else 'Yes'}",
        border_style="green"
    ))
    
    console.print("\n[green]Press Ctrl+C to stop watching[/green]\n")
    
    try:
        run_watcher_daemon(
            list(watch_paths),
            destination,
            use_smart_classification=smart,
            scan_security=not no_security
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopping watcher...[/yellow]")
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        raise click.Abort()


@cli.command()
def webui():
    """
    Launch web interface
    
    Opens the web-based dashboard for file organization.
    """
    console.print(Panel.fit(
        f"[bold blue]Launching Web Interface[/bold blue]\n"
        f"URL: http://{config.WEB_HOST}:{config.WEB_PORT}\n"
        f"Press Ctrl+C to stop",
        border_style="blue"
    ))
    
    try:
        import uvicorn
        uvicorn.run("src.web_app:app", host=config.WEB_HOST, port=config.WEB_PORT, reload=False)
    except ImportError:
        console.print("[red]✗ FastAPI/Uvicorn not installed. Install with: pip install fastapi uvicorn[/red]")
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        raise click.Abort()


def display_organization_results(stats: dict):
    """Display organization results in a formatted table"""
    table = Table(title="Organization Results", show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right", style="green")
    
    table.add_row("Total Files", str(stats.get('total_files', 0)))
    table.add_row("Organized", str(stats.get('organized_files', 0)))
    table.add_row("Skipped", str(stats.get('skipped_files', 0)))
    table.add_row("Failed", str(stats.get('failed_files', 0)))
    table.add_row("Total Size", get_file_size_formatted(stats.get('total_size', 0)))
    
    if 'start_time' in stats and 'end_time' in stats:
        duration = (stats['end_time'] - stats['start_time']).total_seconds()
        table.add_row("Duration", f"{duration:.2f}s")
    
    console.print(table)
    
    # Show categories
    if stats.get('categories'):
        console.print("\n[bold]Files by Category:[/bold]")
        for category, count in sorted(stats['categories'].items(), key=lambda x: x[1], reverse=True):
            console.print(f"  • {category}: {count} files")


if __name__ == '__main__':
    cli()

