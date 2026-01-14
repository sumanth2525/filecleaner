#!/usr/bin/env python3
"""
Quick Start Script for File Organizer Agent
Run this to get started quickly
"""

import os
import sys
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table

console = Console()


def check_requirements():
    """Check if requirements are installed"""
    try:
        import yaml
        import click
        import fastapi
        return True
    except ImportError:
        return False


def install_requirements():
    """Install requirements"""
    console.print("[cyan]Installing requirements...[/cyan]")
    os.system(f"{sys.executable} -m pip install -r requirements.txt")


def setup_env():
    """Setup environment file"""
    if not Path('.env').exists():
        console.print("[cyan]Creating .env file...[/cyan]")
        with open('.env.example', 'r') as src, open('.env', 'w') as dst:
            dst.write(src.read())
        console.print("[green]✓[/green] Created .env file")
    else:
        console.print("[yellow]⚠[/yellow] .env file already exists")


def show_welcome():
    """Show welcome message"""
    welcome = """
    [bold cyan]🗂️  File Organizer Agent[/bold cyan]
    [dim]Advanced File Management System[/dim]
    
    This quick start will help you:
    • Install dependencies
    • Configure your environment  
    • Run your first organization
    """
    console.print(Panel(welcome, border_style="cyan"))


def show_menu():
    """Show main menu"""
    table = Table(title="What would you like to do?", show_header=False)
    table.add_column("Option", style="cyan", width=5)
    table.add_column("Description")
    
    table.add_row("1", "Organize Downloads folder")
    table.add_row("2", "Organize custom folder")
    table.add_row("3", "Find duplicates")
    table.add_row("4", "Security scan")
    table.add_row("5", "Launch web interface")
    table.add_row("6", "View documentation")
    table.add_row("0", "Exit")
    
    console.print(table)


def organize_downloads():
    """Quick organize downloads"""
    downloads = Path.home() / 'Downloads'
    organized = downloads / 'Organized'
    
    console.print(f"\n[cyan]Source:[/cyan] {downloads}")
    console.print(f"[cyan]Destination:[/cyan] {organized}")
    
    if Confirm.ask("\nProceed with organization?"):
        import subprocess
        subprocess.run([sys.executable, 'cli.py', 'quick', '--downloads', '--dry-run'])
        
        if Confirm.ask("\nLooks good? Run for real?"):
            subprocess.run([sys.executable, 'cli.py', 'quick', '--downloads'])


def organize_custom():
    """Organize custom folder"""
    source = Prompt.ask("Enter source folder path")
    destination = Prompt.ask("Enter destination folder path")
    
    import subprocess
    console.print("\n[cyan]Running dry-run first...[/cyan]")
    subprocess.run([sys.executable, 'cli.py', 'organize', source, destination, '--dry-run'])
    
    if Confirm.ask("\nLooks good? Run for real?"):
        subprocess.run([sys.executable, 'cli.py', 'organize', source, destination, '--report'])


def find_duplicates():
    """Find duplicates"""
    directory = Prompt.ask("Enter directory to scan")
    
    import subprocess
    subprocess.run([sys.executable, 'cli.py', 'duplicates', directory])


def security_scan():
    """Run security scan"""
    directory = Prompt.ask("Enter directory to scan")
    
    import subprocess
    subprocess.run([sys.executable, 'cli.py', 'security-scan', directory, '--report'])


def launch_web():
    """Launch web interface"""
    console.print("\n[cyan]Launching web interface...[/cyan]")
    console.print("[cyan]Opening http://localhost:8000[/cyan]")
    
    import subprocess
    subprocess.run([sys.executable, 'cli.py', 'webui'])


def show_docs():
    """Show documentation"""
    console.print("\n[bold]Documentation Files:[/bold]")
    console.print("• README.md - Main documentation")
    console.print("• USAGE.md - Detailed usage guide")
    console.print("• CONTRIBUTING.md - Contribution guidelines")
    console.print("\n[cyan]Opening README.md...[/cyan]")
    
    # Try to open with default viewer
    readme = Path('README.md')
    if readme.exists():
        if sys.platform == 'win32':
            os.startfile(readme)
        elif sys.platform == 'darwin':
            os.system(f'open {readme}')
        else:
            os.system(f'xdg-open {readme}')


def main():
    """Main function"""
    show_welcome()
    
    # Check if requirements are installed
    if not check_requirements():
        console.print("[yellow]⚠ Requirements not installed[/yellow]")
        if Confirm.ask("Install requirements now?"):
            install_requirements()
        else:
            console.print("[red]Please install requirements first: pip install -r requirements.txt[/red]")
            return
    
    # Setup environment
    setup_env()
    
    # Main loop
    while True:
        console.print("\n")
        show_menu()
        
        choice = Prompt.ask("\nEnter your choice", choices=['0', '1', '2', '3', '4', '5', '6'])
        
        if choice == '0':
            console.print("\n[cyan]Goodbye! 👋[/cyan]")
            break
        elif choice == '1':
            organize_downloads()
        elif choice == '2':
            organize_custom()
        elif choice == '3':
            find_duplicates()
        elif choice == '4':
            security_scan()
        elif choice == '5':
            launch_web()
        elif choice == '6':
            show_docs()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")

