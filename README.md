# envcheck

**envcheck** is a zero-dependency Python 3 CLI tool that scans your source code for environment variable usage and compares it against `.env` and `.env.example` files to detect:

- **Missing variables** — used in code but not defined in `.env` or `.env.example`
- **Unused variables** — defined in `.env`/`.env.example` but not referenced in code

Supported languages: **Python** (`.py`), **JavaScript** (`.js`, `.jsx`), **TypeScript** (`.ts`, `.tsx`).

---

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd envcheck

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Run tests to verify installation
.venv/bin/pytest
```

All 137 tests should pass.

---

## CLI Usage

```bash
envcheck [PATH] [OPTIONS]
```

### Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `PATH` | `.` | Project root directory to scan |

### Options

| Flag | Description |
|------|-------------|
| `--env-file FILE` | Path to `.env` file (default: `.env` in project root) |
| `--example-file FILE` | Path to `.env.example` file (default: `.env.example` in project root) |
| `--example` | Show variables only in `.env.example` or only in `.env` |
| `--strict` | Treat unused variables as errors (exit code 1) |
| `--no-color` | Disable colored terminal output |
| `--version` | Show version and exit |
| `--help` | Show help message and exit |

### Exit Codes

| Code | Meaning |
|------|---------|
| `0` | Success — no missing variables (and no unused variables unless `--strict`) |
| `1` | Missing variables found, **or** `--strict` with unused variables |
| `2` | Invalid project path (directory does not exist) |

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

# Custom env file locations
envcheck --env-file .env.local --example-file .env.example.local
```

---

## How It Works

1. **Parses** `.env` and `.env.example` for defined variables (supports quotes, multiline values, variable interpolation `${VAR}`/`$VAR`, escape sequences)
2. **Scans** source files recursively (skipping `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`, `build`, hidden dirs)
3. **Detects** variable usage via patterns:
   - Python: `os.environ["VAR"]`, `os.environ.get("VAR")`, `os.getenv("VAR")`, `os.environ.setdefault("VAR", ...)`, `getenv("VAR")`
   - JS/TS: `process.env.VAR`, `process.env["VAR"]`, `process.env.get("VAR")`, destructuring `const { VAR } = process.env`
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
.venv/bin/pytest --cov=src/envcheck

# Run specific test module
.venv/bin/pytest tests/test_parser.py -v
```

---

## License

MIT