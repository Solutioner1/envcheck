# Contributing to envcheck

Thank you for your interest in contributing to envcheck!

## Development Setup

```bash
# Clone the repository
git clone <repo-url>
cd envcheck

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install package with development dependencies
pip install -e ".[dev]"

# Run tests
pytest -q
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=envcheck

# Run specific test module
pytest tests/test_scanner.py -v

# Run integration tests
pytest tests/test_integration.py -v
```

## Making Changes

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Make your changes
3. Ensure all tests pass: `pytest -q`
4. Add tests for new functionality
5. Update `README.md` if behavior changes
6. Commit with a clear message
7. Push and create a Pull Request

## Coding Standards

- Use `pathlib.Path` for all file path operations (cross-platform)
- Use UTF-8 encoding for all file reads/writes
- Support both `\n` and `\r\n` line endings
- Keep changes minimal and focused
- Maintain backward compatibility

## Pull Requests

- Reference an issue or milestone in your PR description
- Ensure CI passes on all platforms
- Keep PR descriptions clear and concise