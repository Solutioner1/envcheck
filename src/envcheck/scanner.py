"""Scanner for finding environment variable usage in source code files."""

import os
import re
from pathlib import Path
from typing import Set, List, Tuple


# Patterns for different environment variable access methods
PYTHON_PATTERNS = [
    re.compile(r'os\.environ\s*\[\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\]'),
    re.compile(r'os\.environ\.get\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']'),
    re.compile(r'os\.getenv\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']'),
    re.compile(r'getenv\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']'),
]

JS_PATTERNS = [
    # process.env.get("VAR") - must come before dot notation
    re.compile(r'process\.env\.get\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\)'),
    # process.env["VAR"]
    re.compile(r'process\.env\s*\[\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\]'),
    # process.env.VAR - but not process.env.get (exclude "get" specifically)
    re.compile(r'process\.env\s*\.\s*(?!get\b)([A-Za-z_][A-Za-z0-9_]*)\b'),
]

# File extensions to scan
PYTHON_EXTS = {'.py'}
JS_EXTS = {'.js', '.jsx', '.ts', '.tsx'}
ALL_EXTS = PYTHON_EXTS | JS_EXTS

# Directories to skip
SKIP_DIRS = {'.git', 'node_modules', '.venv', 'venv', '__pycache__', '.pytest_cache', 'dist', 'build'}


def should_skip_dir(dirname: str) -> bool:
    """Check if a directory should be skipped during scanning."""
    return dirname in SKIP_DIRS or dirname.startswith('.')


def get_file_patterns(file_path: Path) -> List[re.Pattern]:
    """Get the appropriate regex patterns for a file based on its extension."""
    ext = file_path.suffix.lower()
    if ext in PYTHON_EXTS:
        return PYTHON_PATTERNS
    elif ext in JS_EXTS:
        return JS_PATTERNS
    return []


def scan_file(file_path: Path) -> Set[str]:
    """
    Scan a single file for environment variable usage.

    Returns a set of variable names found.
    """
    vars_found = set()

    try:
        content = file_path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return vars_found

    patterns = get_file_patterns(file_path)
    if not patterns:
        return vars_found

    for pattern in patterns:
        matches = pattern.findall(content)
        vars_found.update(matches)

    return vars_found


def scan_directory(root_path: Path) -> Set[str]:
    """
    Recursively scan a directory for environment variable usage.

    Returns a set of all variable names found across all scanned files.
    """
    all_vars = set()

    for dirpath, dirnames, filenames in os.walk(root_path):
        # Filter out skipped directories in-place
        dirnames[:] = [d for d in dirnames if not should_skip_dir(d)]

        for filename in filenames:
            file_path = Path(dirpath) / filename
            if file_path.suffix.lower() in ALL_EXTS:
                vars_found = scan_file(file_path)
                all_vars.update(vars_found)

    return all_vars


def scan_project(root_path: Path = None) -> Set[str]:
    """
    Scan the project for environment variable usage.

    Args:
        root_path: Root directory to scan (defaults to current working directory)

    Returns:
        Set of all environment variable names found in source code
    """
    if root_path is None:
        root_path = Path.cwd()

    return scan_directory(root_path)