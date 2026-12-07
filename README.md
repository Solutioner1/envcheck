# envcheck

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![CI](https://github.com/Solutioner1/envcheck/workflows/CI/badge.svg)
![PyPI](https://img.shields.io/pypi/v/envcheck?label=PyPI)
![Python](https://img.shields.io/pypi/pyversions/envcheck)

**envcheck** is a zero-dependency Python 3 CLI tool that scans your source code for environment variable usage and compares it against `.env` and `.env.example` files to detect:

- **Missing variables** — used in code but not defined in `.env` or `.env.example`
- **Unused variables** — defined in `.env`/`.env.example` but not referenced in code

Supported languages: **Python** (`.py`), **JavaScript** (`.js`, `.jsx`), **TypeScript** (`.ts`, `.tsx`), **Shell** (`.sh`, `.bash`), **Vite** (`import.meta.env` in `.js`, `.jsx`, `.ts`, `.tsx`).

---

## Installation

```bash
# Clone the repository
git clone https://github.com/Solutioner1/envcheck.git
cd envcheck

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install with dev dependencies
pip install -e ".[dev]"

# Run tests to verify installation
.venv/bin/pytest
```

All tests should pass.

---

## CLI Usage

```bash
envcheck [PATH] [OPTIONS]
```

### Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `PATH` | `.` | Project root directory to scan (default: current directory) |

### Options

| Flag | Description |
|------|-------------|
| `--env-file FILE` | Path to `.env` file (default: `.env` in project root) |
| `--example-file FILE` | Path to `.env.example` file (default: `.env.example` in project root) |
| `--example` | Show variables only in `.env.example` or only in `.env` |
| `--strict` | Treat unused variables as errors (exit code 1) |
| `--no-color` | Disable colored terminal output |
| `--json` | Output results as JSON for CI/CD integration |
| `--config FILE` | Path to config file (default: `.envcheck.toml` in project root) |
| `--version` | Show version and exit |
| `--help` | Show help message and exit |

### Exit Codes

| Code | Meaning |
|------|---------|
| `0` | Success — no missing variables (and no unused variables unless `--strict`) |
| `1` | Missing variables found, **or** `--strict` with unused variables |
| `2` | Invalid project path (directory does not exist) |
| `3` | `.env` file parse error (syntax error in file) |

---

## Real Output Demo

Create a test project to see envcheck in action:

```bash
$ mkdir demo && cd demo
$ echo 'import os
os.environ["API_KEY"]
os.environ["DATABASE_URL"]' > main.py
$ echo 'API_KEY=secret
PORT=5432' > .env
$ envcheck --no-color
```

```
✗ Missing variables (used in code, not in .env/.env.example):
  DATABASE_URL

⚠ Unused variables (defined but not used in code):
  PORT
```

<details>
<summary>With colors (default)</summary>

```bash
$ envcheck
```

```
✗ Missing variables (used in code, not in .env/.env.example):
  DATABASE_URL

⚠ Unused variables (defined but not used in code):
  PORT
```

</details>

```bash
$ envcheck --json
```

```json
{
  "missing": ["DATABASE_URL"],
  "unused": ["PORT"],
  "defined_in_env": ["API_KEY", "PORT"],
  "defined_in_example": [],
  "used_in_code": ["API_KEY", "DATABASE_URL"],
  "exit_code": 1
}
```

---

## Examples

```bash
# Check current directory
envcheck

# Check specific project
envcheck /path/to/project

# Show .env vs .env.example differences
envcheck --example

# Fail on unused variables (CI-friendly)
envcheck --strict

# Disable colors for logs/pipes
envcheck --no-color

# JSON output for CI/CD pipelines
envcheck --json

# Custom env file locations
envcheck --env-file .env.local --example-file .env.example.local

# Use custom config file
envcheck --config .envcheck.prod.toml
```

---

## Configuration

Create a `.envcheck.toml` file in your project root to customize behavior:

```toml
# Directories to skip (in addition to built-ins)
skip_dirs = ["my_custom_dir", "vendor", "target"]

# File patterns to skip (glob patterns)
skip_patterns = [
    "*.test.py",
    "*_test.py",
    "tests/**",
    "cypress/**",
    "playwright/**",
]

# Variables to exclude from checks
exclude_vars = ["CI", "GITHUB_ACTIONS", "NODE_ENV", "VERCEL", "NETLIFY", "RENDER"]
```

---

## How It Works

1. **Parses** `.env` and `.env.example` for defined variables (supports quotes, multiline values, variable interpolation `${VAR}`/`$VAR`, escape sequences)
2. **Scans** source files recursively (skipping `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`, `build`, hidden dirs)
3. **Detects** variable usage via patterns:
   - Python: `os.environ["VAR"]`, `os.environ.get("VAR")`, `os.getenv("VAR")`, `os.environ.setdefault("VAR", ...)`, `getenv("VAR")`
   - JS/TS: `process.env.VAR`, `process.env["VAR"]`, `process.env.get("VAR")`, destructuring `const { VAR } = process.env`
   - Vite/ESM: `import.meta.env.VAR`, `import.meta.env["VAR"]`
   - Shell: `$VAR`, `${VAR}`, `${VAR:-default}`, `${VAR-default}`, `${VAR:?error}`, `${VAR=default}`, `${VAR+alt}`
4. **Reports** missing/unused variables with formatted output

---

## Project Structure

```
envcheck/
├── src/envcheck/
│   ├── __init__.py
│   ├── cli.py        # Argument parsing & main entry point
│   ├── parser.py     # .env/.env.example parsing
│   ├── scanner.py    # Source code scanning
│   └── report.py     # Report formatting & comparison logic
├── tests/
│   ├── test_cli.py
│   ├── test_parser.py
│   ├── test_report.py
│   └── test_scanner.py
├── pyproject.toml
└── README.md
```

---

## Development

```bash
# Run all tests
.venv/bin/pytest

# Run with coverage
.venv/bin/pytest --cov=envcheck

# Run specific test module
.venv/bin/pytest tests/test_parser.py -v
```

---

## Known Limitations

### Regex-Based Scanning

**envcheck** uses regular expressions to detect environment variable usage in source code. This approach has several trade-offs:

| Limitation | Impact | Workaround |
|------------|--------|------------|
| **No semantic analysis** | Cannot distinguish between runtime values and string literals (e.g., `console.log("process.env.FOO")` in a comment or string) | Avoid variable-like strings in comments/logs, or use `--example` to cross-reference |
| **Dynamic access patterns missed** | Cannot detect computed access like `process.env[prefix + "KEY"]` or `os.environ.get(var_name)` | Use direct string literals for env var names |
| **No import/require resolution** | Variables imported from config modules (`import { FOO } from './config'`) are not traced to their source | Define variables directly in `.env` or use `--example` |
| **Framework-specific patterns** | Only covers common patterns (os.environ, process.env, import.meta.env) | Add custom patterns for other frameworks if needed |
| **False positives in tests/mocks** | Test files with mock env vars may trigger "unused" warnings | Place test env vars in `.env.test` or exclude test dirs |

### Supported Patterns Summary

| Language | Patterns Detected |
|----------|-------------------|
| **Python** | `os.environ["VAR"]`, `os.environ.get("VAR")`, `os.getenv("VAR")`, `os.environ.setdefault("VAR", ...)`, `getenv("VAR")` |
| **JS/TS** | `process.env.VAR`, `process.env["VAR"]`, `process.env.get("VAR")`, `import.meta.env.VAR`, `import.meta.env["VAR"]`, destructuring `const { VAR } = process.env` |
| **Shell** | `$VAR`, `${VAR}`, `${VAR:-default}`, `${VAR-default}`, `${VAR:?error}`, `${VAR=default}`, `${VAR+alt}` |

### False Positive / Negative Examples

```python
# FALSE POSITIVE: string literal in comment/log
print("Checking process.env.API_KEY")  # Not actually reading env var

# FALSE NEGATIVE: dynamic access
prefix = "API_"
key = prefix + "KEY"  # Dynamic - not detected
os.environ.get(key)   # Variable used at runtime but not found
```

For projects with complex patterns, consider supplementing envcheck with manual review or framework-specific tools.

---

## License

MIT
