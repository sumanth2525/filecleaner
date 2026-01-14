# Contributing to File Organizer Agent

Thank you for your interest in contributing to File Organizer Agent! This document provides guidelines and instructions for contributing.

## Code of Conduct

Be respectful, inclusive, and constructive in all interactions.

## How to Contribute

### Reporting Bugs

1. Check if the bug already exists in [Issues](https://github.com/yourusername/file-organizer-agent/issues)
2. If not, create a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - System information (OS, Python version)
   - Relevant logs

### Suggesting Features

1. Open an issue with the `enhancement` label
2. Describe the feature and its use case
3. Explain why it would be useful
4. Provide examples if possible

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests if applicable
5. Update documentation
6. Commit with clear messages
7. Push to your fork
8. Open a Pull Request

### Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/file-organizer-agent.git
cd file-organizer-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install in development mode
pip install -e .
pip install -r requirements.txt

# Run tests
python -m pytest tests/
```

### Coding Standards

- Follow PEP 8
- Use type hints
- Write docstrings for functions and classes
- Add comments for complex logic
- Keep functions focused and small

### Testing

- Write unit tests for new features
- Ensure existing tests pass
- Test on multiple platforms if possible

## Questions?

Feel free to open an issue or discussion if you have questions!

