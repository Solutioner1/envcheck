# envcheck

A zero-dependency Python CLI tool to check environment variables in your code against `.env` and `.env.example` files.

## Features

- Parses `.env` and `.env.example` files (ignores comments and blank lines)
- Scans Python (`.py`) and JavaScript/TypeScript (`.js`, `.jsx`, `.ts`, `.tsx`) files for environment variable usage
- Detects missing variables (used in code but not defined)
- Detects unused variables (defined but not used in code)
- Skips `.git`, `node_modules`, `.venv`, and other common directories
- Configurable exit codes and output formatting

## Installation

```bash
pip install -e .
```

Or install with dev dependencies for testing:

```bash
pip install -e ".[dev]"
```

## Usage

```bash
# Check current directory
envcheck

# Check specific project
envcheck /path/to/project

# Show .env.example differences
envcheck --example

# Treat unused variables as errors (exit code 1)
envcheck --strict

# Disable colored output
envcheck --no-color

# Custom .env file locations
envcheck --env-file .env.local --example-file .env.example.local
```

## Exit Codes

- `0`: All checks passed
- `1`: Missing variables found, or unused variables found with `--strict`
- `2`: Project path does not exist

## Supported Patterns

### Python
- `os.environ["VAR"]`
- `os.environ.get("VAR")`
- `os.getenv("VAR")`
- `getenv("VAR")` (when imported from os)

### JavaScript/TypeScript
- `process.env.VAR`
- `process.env["VAR"]`
- `process.env.get("VAR")`

## Example

Given a project with:

**.env:**
```env
API_KEY=secret123
DEBUG=true
```

**main.py:**
```python
import os
api_key = os.environ["API_KEY"]
debug = os.getenv("DEBUG")
missing = os.environ["MISSING_VAR"]
```

Running `envcheck` will report:
```
✗ Missing variables (used in code, not in .env/.env.example):
  MISSING_VAR
```

Exit code: `1`