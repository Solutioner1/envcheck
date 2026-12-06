"""Scanner for finding environment variable usage in source code files."""

import os
import re
from pathlib import Path
from typing import Set, List, Tuple


class ScanError(Exception):
    """Exception raised for file scanning errors."""

    def __init__(self, message: str, file_path: Path = None):
        self.file_path = file_path
        if file_path:
            super().__init__(f"{file_path}: {message}")
        else:
            super().__init__(message)


# Patterns for different environment variable access methods
PYTHON_PATTERNS = [
    re.compile(r'os\.environ\s*\[\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\]'),
    re.compile(r'os\.environ\.get\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']'),
    re.compile(r'os\.getenv\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']'),
    re.compile(r'getenv\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']'),
    re.compile(r'os\.environ\.setdefault\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']'),
]

# JS patterns that capture single variables directly
JS_PATTERNS = [
    # process.env.get("VAR") - must come before dot notation
    re.compile(r'process\.env\.get\s*\(\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\)'),
    # process.env["VAR"] / process.env['VAR']
    re.compile(r'process\.env\s*\[\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\]'),
    # process.env.VAR - but not process.env.get (exclude "get" specifically)
    re.compile(r'process\.env\s*\.\s*(?!get\b)([A-Za-z_][A-Za-z0-9_]*)\b'),
]

# Vite / modern ESM env access in JS/TS
VITE_ENV_PATTERNS = [
    re.compile(r'import\.meta\.env\s*\[\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\]'),
    re.compile(r'import\.meta\.env\s*\.\s*([A-Za-z_][A-Za-z0-9_]*)\b'),
]

# Shell script env access: ${VAR:-fallback}, ${VAR-fallback}, ${VAR:?msg}, or $UPPER_VAR
SHELL_PATTERNS = [
    re.compile(r'\$\{([A-Z_][A-Z0-9_]*)(?::?[-=?+][^}]*)?\}'),
    re.compile(r'(?<!\$)\$([A-Z_][A-Z0-9_]*)\b'),
]

# Pattern to detect destructuring from process.env
# Handles: const { VAR1, VAR2 } = process.env;
# const { VAR1: alias } = process.env;
# const { VAR1, VAR2 }: { VAR1: string } = process.env;  (TypeScript)
JS_DESTRUCTURING_PATTERN = re.compile(
    r'(?:const|let|var)\s+\{([^}]+)\}\s*(?::\s*\{[^}]+\})?\s*=\s*process\.env\b'
)

# Pattern to extract individual variable names from destructuring braces
# Handles: VAR, VAR: alias, with optional whitespace
DESTRUCTURING_VAR_PATTERN = re.compile(
    r'([A-Za-z_][A-Za-z0-9_]*)\s*(?::\s*[A-Za-z_][A-Za-z0-9_]*)?'
)

# File extensions to scan
PYTHON_EXTS = {'.py'}
JS_EXTS = {'.js', '.jsx', '.ts', '.tsx'}
SHELL_EXTS = {'.sh', '.bash'}
ALL_EXTS = PYTHON_EXTS | JS_EXTS | SHELL_EXTS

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
        return JS_PATTERNS + VITE_ENV_PATTERNS
    elif ext in SHELL_EXTS:
        return SHELL_PATTERNS
    return []


def scan_file(file_path: Path) -> Set[str]:
    """
    Scan a single file for environment variable usage.

    Returns a set of variable names found.

    Silently skips files that cannot be read (binary files, permission errors, etc.)
    """
    vars_found = set()

    try:
        # Check if it's a symlink first - handle broken symlinks
        if file_path.is_symlink():
            try:
                # This will raise OSError if the target doesn't exist
                file_path.resolve(strict=True)
            except OSError:
                # Broken symlink - skip silently
                return vars_found

        content = file_path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        # Skip binary files, permission errors, etc.
        return vars_found

    patterns = get_file_patterns(file_path)
    if not patterns:
        return vars_found

    for pattern in patterns:
        matches = pattern.findall(content)
        vars_found.update(matches)

    # Handle JS destructuring: const { VAR1, VAR2: alias } = process.env;
    if file_path.suffix.lower() in JS_EXTS:
        destructuring_matches = JS_DESTRUCTURING_PATTERN.findall(content)
        for match in destructuring_matches:
            # Extract individual variable names from the braces content
            var_matches = DESTRUCTURING_VAR_PATTERN.findall(match)
            vars_found.update(var_matches)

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