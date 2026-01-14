"""
Setup file for File Organizer Agent
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="file-organizer-agent",
    version="1.0.0",
    author="File Organizer Team",
    author_email="contact@fileorganizer.dev",
    description="Advanced file organization, classification, and security scanning system",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/file-organizer-agent",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Intended Audience :: Developers",
        "Topic :: System :: Filesystems",
        "Topic :: Utilities",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "file-organizer=cli:cli",
        ],
    },
    include_package_data=True,
    keywords="file organizer organization automation classifier security PII scanner duplicate finder",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/file-organizer-agent/issues",
        "Source": "https://github.com/yourusername/file-organizer-agent",
        "Documentation": "https://github.com/yourusername/file-organizer-agent/wiki",
    },
)

