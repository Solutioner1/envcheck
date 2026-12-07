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


def _strip_python_comments_and_strings(content: str) -> str:
    """
    Strip comments and string literals from Python code to avoid false positives.

    Handles:
    - # comments (not inside strings)
    - Triple-quoted strings (""\" or \"\"\") - docstrings and multiline strings (stripped)
    - Single-quoted and double-quoted strings (including escaped quotes) - preserved for pattern matching
    """
    result = []
    i = 0
    n = len(content)
    in_single_quote = False
    in_double_quote = False
    in_triple_single = False
    in_triple_double = False
    in_comment = False
    escaped = False

    while i < n:
        ch = content[i]

        if in_comment:
            if ch == '\n':
                in_comment = False
                result.append(ch)
            i += 1
            continue

        if in_triple_single:
            # Inside triple-single-quoted string - skip everything until closing '''
            if ch == "'" and i + 2 < n and content[i+1] == "'" and content[i+2] == "'":
                i += 3
                in_triple_single = False
            else:
                i += 1
            continue

        if in_triple_double:
            # Inside triple-double-quoted string - skip everything until closing """
            if ch == '"' and i + 2 < n and content[i+1] == '"' and content[i+2] == '"':
                i += 3
                in_triple_double = False
            else:
                i += 1
            continue

        if in_single_quote:
            # Inside single-quoted string - keep content for pattern matching
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == "'":
                in_single_quote = False
            i += 1
            continue

        if in_double_quote:
            # Inside double-quoted string - keep content for pattern matching
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double_quote = False
            i += 1
            continue

        # Not in string or comment
        if ch == '#':
            in_comment = True
            result.append(' ')  # Replace with space to preserve line structure
            i += 1
            continue
        elif ch == '"' and i + 2 < n and content[i+1] == '"' and content[i+2] == '"':
            in_triple_double = True
            i += 3
            continue
        elif ch == "'" and i + 2 < n and content[i+1] == "'" and content[i+2] == "'":
            in_triple_single = True
            i += 3
            continue
        elif ch == '"':
            in_double_quote = True
            result.append(ch)
            i += 1
            continue
        elif ch == "'":
            in_single_quote = True
            result.append(ch)
            i += 1
            continue
        else:
            result.append(ch)
            i += 1

    return ''.join(result)


def _strip_js_comments_and_strings(content: str) -> str:
    """
    Strip comments and string literals from JavaScript/TypeScript code.

    Handles:
    - // single-line comments
    - /* */ multi-line comments
    - Template literals (`...`)
    - Single-quoted strings ('...')
    - Double-quoted strings ("...")
    """
    result = []
    i = 0
    n = len(content)
    in_single_quote = False
    in_double_quote = False
    in_template = False
    in_single_line_comment = False
    in_multi_line_comment = False
    escaped = False

    while i < n:
        ch = content[i]
        next_ch = content[i+1] if i + 1 < n else ''

        if in_single_line_comment:
            if ch == '\n':
                in_single_line_comment = False
                result.append(ch)
            else:
                result.append(' ')
            i += 1
            continue

        if in_multi_line_comment:
            result.append(' ')
            if ch == '*' and next_ch == '/':
                result.append(' ')
                i += 2
                in_multi_line_comment = False
                continue
            i += 1
            continue

        if in_template:
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '`':
                in_template = False
            i += 1
            continue

        if in_single_quote:
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == "'":
                in_single_quote = False
            i += 1
            continue

        if in_double_quote:
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double_quote = False
            i += 1
            continue

        # Not in string or comment
        if ch == '/' and next_ch == '/':
            in_single_line_comment = True
            result.append(' ')
            result.append(' ')
            i += 2
            continue
        elif ch == '/' and next_ch == '*':
            in_multi_line_comment = True
            result.append(' ')
            result.append(' ')
            i += 2
            continue
        elif ch == '`':
            in_template = True
            result.append(ch)
            i += 1
            continue
        elif ch == "'":
            in_single_quote = True
            result.append(ch)
            i += 1
            continue
        elif ch == '"':
            in_double_quote = True
            result.append(ch)
            i += 1
            continue
        else:
            result.append(ch)
            i += 1

    return ''.join(result)


def _strip_shell_comments_and_strings(content: str) -> str:
    """
    Strip comments and string literals from Shell script code.

    Handles:
    - # comments (not inside strings)
    - Single-quoted strings ('...')
    - Double-quoted strings ("...")
    - Heredocs (<<EOF ... EOF)
    """
    result = []
    i = 0
    n = len(content)
    in_single_quote = False
    in_double_quote = False
    in_comment = False
    escaped = False

    while i < n:
        ch = content[i]

        if in_comment:
            if ch == '\n':
                in_comment = False
                result.append(ch)
            i += 1
            continue

        if in_single_quote:
            result.append(ch)
            if ch == "'":
                in_single_quote = False
            i += 1
            continue

        if in_double_quote:
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double_quote = False
            i += 1
            continue

        # Not in string or comment
        if ch == '#':
            in_comment = True
            result.append(' ')
            i += 1
            continue
        elif ch == "'":
            in_single_quote = True
            result.append(ch)
            i += 1
            continue
        elif ch == '"':
            in_double_quote = True
            result.append(ch)
            i += 1
            continue
        else:
            result.append(ch)
            i += 1

    return ''.join(result)


def strip_comments_and_strings(content: str, file_path: Path) -> str:
    """Strip comments and string literals from source code based on file extension."""
    ext = file_path.suffix.lower()
    if ext in {'.py'}:
        return _strip_python_comments_and_strings(content)
    elif ext in {'.js', '.jsx', '.ts', '.tsx'}:
        return _strip_js_comments_and_strings(content)
    elif ext in {'.sh', '.bash'}:
        return _strip_shell_comments_and_strings(content)
    return content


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


def should_skip_dir(dirname: str, extra_skip_dirs: list = None) -> bool:
    """Check if a directory should be skipped during scanning."""
    skip_set = SKIP_DIRS
    if extra_skip_dirs:
        skip_set = skip_set | set(extra_skip_dirs)
    return dirname in skip_set or dirname.startswith('.')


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

    # Get file extension to determine patterns and string boundaries
    ext = file_path.suffix.lower()

    # Get string boundaries for Python/JS/TS to filter out matches inside strings
    string_boundaries = []
    if ext == '.py':
        string_boundaries = _find_string_boundaries(content)
    elif ext in {'.js', '.jsx', '.ts', '.tsx'}:
        string_boundaries = _find_js_string_boundaries(content)

    # Strip comments and strings - strings are preserved for pattern matching
    # but we'll filter matches that fall within string boundaries
    content_stripped = strip_comments_and_strings(content, file_path)

    patterns = get_file_patterns(file_path)
    if patterns:
        is_shell = ext in {'.sh', '.bash'}
        if is_shell:
            # For shell scripts, filter matches that fall inside SINGLE-quoted strings.
            # In shell:
            # - Single-quoted strings ('...') prevent ALL variable expansion
            # - Double-quoted strings ("...") allow variable expansion (${VAR}, $VAR)
            # - Therefore, we only filter out matches inside single-quoted strings
            shell_boundaries = _find_shell_string_boundaries(content)
            for pattern in patterns:
                for match in pattern.finditer(content_stripped):
                    match_start = match.start()
                    # Filter out only if inside a single-quoted string
                    if not _is_in_single_quoted_shell_string(match_start, shell_boundaries):
                        vars_found.add(match.group(1))
        else:
            # For Python/JS, filter matches by string boundaries
            for pattern in patterns:
                for match in pattern.finditer(content_stripped):
                    match_start = match.start()
                    if not _is_in_string(match_start, string_boundaries):
                        vars_found.add(match.group(1))

    # Handle JS destructuring: const { VAR1, VAR2: alias } = process.env;
    if ext in {'.js', '.jsx', '.ts', '.tsx'}:
        for match in JS_DESTRUCTURING_PATTERN.finditer(content_stripped):
            match_start = match.start()
            if not _is_in_string(match_start, string_boundaries):
                var_matches = DESTRUCTURING_VAR_PATTERN.findall(match.group(1))
                vars_found.update(var_matches)

    return vars_found


def _find_string_boundaries(content: str) -> list:
    """Find all string literal boundaries in Python code.

    Returns a list of (start, end) tuples for each string literal.
    """
    boundaries = []
    i = 0
    n = len(content)
    in_single_quote = False
    in_double_quote = False
    in_triple_single = False
    in_triple_double = False
    in_comment = False
    escaped = False
    string_start = 0  # Track the start position of the current string

    while i < n:
        ch = content[i]

        if in_comment:
            if ch == '\n':
                in_comment = False
            i += 1
            continue

        if in_triple_single:
            if ch == "'" and i + 2 < n and content[i+1] == "'" and content[i+2] == "'":
                boundaries.append((string_start, i + 3))
                i += 3
                in_triple_single = False
            else:
                i += 1
            continue

        if in_triple_double:
            if ch == '"' and i + 2 < n and content[i+1] == '"' and content[i+2] == '"':
                boundaries.append((string_start, i + 3))
                i += 3
                in_triple_double = False
            else:
                i += 1
            continue

        if in_single_quote:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == "'":
                in_single_quote = False
                boundaries.append((string_start, i + 1))
            i += 1
            continue

        if in_double_quote:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double_quote = False
                boundaries.append((string_start, i + 1))
            i += 1
            continue

        # Not in string or comment
        if ch == '#':
            in_comment = True
            i += 1
            continue
        elif ch == '"' and i + 2 < n and content[i+1] == '"' and content[i+2] == '"':
            in_triple_double = True
            string_start = i
            i += 3
            continue
        elif ch == "'" and i + 2 < n and content[i+1] == "'" and content[i+2] == "'":
            in_triple_single = True
            string_start = i
            i += 3
            continue
        elif ch == '"':
            in_double_quote = True
            string_start = i
            i += 1
            continue
        elif ch == "'":
            in_single_quote = True
            string_start = i
            i += 1
            continue
        else:
            i += 1

    return boundaries


def _find_js_string_boundaries(content: str) -> list:
    """Find all string literal boundaries in JavaScript/TypeScript code.

    Returns a list of (start, end) tuples for each string literal.
    """
    boundaries = []
    i = 0
    n = len(content)
    in_single_quote = False
    in_double_quote = False
    in_template = False
    in_single_line_comment = False
    in_multi_line_comment = False
    escaped = False
    string_start = 0

    while i < n:
        ch = content[i]
        next_ch = content[i+1] if i + 1 < n else ''

        if in_single_line_comment:
            if ch == '\n':
                in_single_line_comment = False
            i += 1
            continue

        if in_multi_line_comment:
            if ch == '*' and next_ch == '/':
                i += 2
                in_multi_line_comment = False
            else:
                i += 1
            continue

        if in_template:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '`':
                in_template = False
                boundaries.append((string_start, i + 1))
            i += 1
            continue

        if in_single_quote:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == "'":
                in_single_quote = False
                boundaries.append((string_start, i + 1))
            i += 1
            continue

        if in_double_quote:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double_quote = False
                boundaries.append((string_start, i + 1))
            i += 1
            continue

        # Not in string or comment
        if ch == '/' and next_ch == '/':
            in_single_line_comment = True
            i += 2
            continue
        elif ch == '/' and next_ch == '*':
            in_multi_line_comment = True
            i += 2
            continue
        elif ch == '`':
            in_template = True
            string_start = i
            i += 1
            continue
        elif ch == "'":
            in_single_quote = True
            string_start = i
            i += 1
            continue
        elif ch == '"':
            in_double_quote = True
            string_start = i
            i += 1
            continue
        else:
            i += 1

    return boundaries


def _find_shell_string_boundaries(content: str) -> list:
    """Find all string literal boundaries in Shell script code.

    Returns a list of (start, end, quote_type) tuples where quote_type is
    'single' for single-quoted strings and 'double' for double-quoted strings.

    This distinction is important because in shell:
    - Single-quoted strings ('...') prevent ALL variable expansion
    - Double-quoted strings ("...") allow variable expansion (${VAR}, $VAR)
    """
    boundaries = []
    i = 0
    n = len(content)
    in_single_quote = False
    in_double_quote = False
    in_comment = False
    escaped = False
    string_start = 0

    while i < n:
        ch = content[i]

        if in_comment:
            if ch == '\n':
                in_comment = False
            i += 1
            continue

        if in_single_quote:
            if ch == "'":
                in_single_quote = False
                boundaries.append((string_start, i + 1, 'single'))
            i += 1
            continue

        if in_double_quote:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double_quote = False
                boundaries.append((string_start, i + 1, 'double'))
            i += 1
            continue

        # Not in string or comment
        if ch == '#':
            in_comment = True
            i += 1
            continue
        elif ch == "'":
            in_single_quote = True
            string_start = i
            i += 1
            continue
        elif ch == '"':
            in_double_quote = True
            string_start = i
            i += 1
            continue
        else:
            i += 1

    return boundaries


def _is_in_single_quoted_shell_string(pos: int, boundaries: list) -> bool:
    """Check if a position falls within a single-quoted string in shell code.

    This is used because single-quoted strings in shell prevent all variable
    expansion, so we should not detect env vars inside them.
    """
    for start, end, quote_type in boundaries:
        if quote_type == 'single' and start <= pos < end:
            return True
    return False


def _is_in_string(pos: int, boundaries: list) -> bool:
    """Check if a position falls within any string boundary."""
    for start, end in boundaries:
        if start <= pos < end:
            return True
    return False


def should_skip_path(file_path: Path, skip_patterns: list = None) -> bool:
    """Check if a file path matches any skip pattern."""
    if skip_patterns is None:
        return False
    import fnmatch
    path_str = str(file_path)
    for pattern in skip_patterns:
        if fnmatch.fnmatch(path_str, pattern) or fnmatch.fnmatch(file_path.name, pattern):
            return True
        # Also check with forward slashes for consistency
        if fnmatch.fnmatch(path_str.replace('\\', '/'), pattern.replace('\\', '/')):
            return True
    return False


def scan_directory(root_path: Path, extra_skip_dirs: list = None, skip_patterns: list = None) -> Set[str]:
    """
    Recursively scan a directory for environment variable usage.

    Args:
        root_path: Root directory to scan
        extra_skip_dirs: Additional directories to skip
        skip_patterns: File patterns to skip (glob patterns)

    Returns:
        Set of all variable names found across all scanned files.
    """
    all_vars = set()

    for dirpath, dirnames, filenames in os.walk(root_path):
        # Filter out skipped directories in-place
        dirnames[:] = [d for d in dirnames if not should_skip_dir(d, extra_skip_dirs)]

        for filename in filenames:
            file_path = Path(dirpath) / filename
            if file_path.suffix.lower() in ALL_EXTS:
                # Check if file matches skip patterns
                if should_skip_path(file_path, skip_patterns):
                    continue
                vars_found = scan_file(file_path)
                all_vars.update(vars_found)

    return all_vars


def scan_project(root_path: Path = None, extra_skip_dirs: list = None, skip_patterns: list = None) -> Set[str]:
    """
    Scan the project for environment variable usage.

    Args:
        root_path: Root directory to scan (defaults to current working directory)
        extra_skip_dirs: Additional directories to skip

    Returns:
        Set of all environment variable names found in source code
    """
    if root_path is None:
        root_path = Path.cwd()

    return scan_directory(root_path, extra_skip_dirs, skip_patterns)