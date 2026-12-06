"""Parser for .env and .env.example files."""

import re
from pathlib import Path
from typing import Dict, Set


class EnvParseError(Exception):
    """Exception raised for .env file parsing errors."""

    def __init__(self, message: str, file_path: Path, line_number: int = None):
        self.file_path = file_path
        self.line_number = line_number
        if line_number:
            super().__init__(f"{file_path}:{line_number}: {message}")
        else:
            super().__init__(f"{file_path}: {message}")


def _unescape_double_quoted(value: str) -> str:
    """Unescape escape sequences in double-quoted values."""
    # Handle escape sequences: \n, \t, \r, \\, \", \'
    # Process in order: first \\ then others to avoid double-processing
    value = value.replace('\\\\', '\x00')  # Temporary placeholder for \\
    value = value.replace('\\n', '\n')
    value = value.replace('\\t', '\t')
    value = value.replace('\\r', '\r')
    value = value.replace('\\"', '"')
    value = value.replace("\\'", "'")  # Handle escaped single quote
    value = value.replace('\x00', '\\')  # Restore \\
    return value


def _interpolate_variables(value: str, vars_dict: Dict[str, str]) -> str:
    """Interpolate ${VAR} and $VAR references in value using vars_dict."""
    # Pattern matches ${VAR} or $VAR (but not escaped \$)
    def replace_var(match):
        # Group 1 is the variable name (with or without braces)
        var_name = match.group(1) or match.group(2)
        # Return the value if found, otherwise empty string
        return vars_dict.get(var_name, '')

    # Match ${VAR} or $VAR but not \$
    # Negative lookbehind for backslash to avoid escaped dollar
    pattern = re.compile(r'(?<!\\)(?:\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*))')
    return pattern.sub(replace_var, value)


def parse_env_file(file_path: Path) -> Dict[str, str]:
    """
    Parse a .env or .env.example file and return a dictionary of key-value pairs.

    Ignores comments (lines starting with #) and blank lines.
    Handles quoted values and exports.
    Supports multiline values, variable interpolation, and escape sequences.

    Raises:
        EnvParseError: If the file contains syntax errors (unclosed quotes, invalid keys, etc.)
    """
    result = {}

    if not file_path.exists():
        return result

    content = file_path.read_text(encoding="utf-8")

    lines = content.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i]
        line_number = i + 1
        stripped = line.strip()

        # Skip empty lines and comments
        if not stripped or stripped.startswith('#'):
            i += 1
            continue

        # Check for export prefix
        export_match = re.match(r'^\s*export\s+', stripped)
        if export_match:
            stripped = stripped[export_match.end():]

        # Match KEY=VALUE pattern
        match = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$', stripped)
        if not match:
            # Check if it looks like an invalid key (has = but invalid name)
            if '=' in stripped:
                # Try to extract potential key
                potential_key = stripped.split('=')[0].strip()
                if potential_key and not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', potential_key):
                    raise EnvParseError(
                        f"Invalid variable name '{potential_key}' (must start with letter/underscore, contain only alphanumeric/underscore)",
                        file_path,
                        line_number
                    )
            # Silently ignore lines that don't match KEY=VALUE format (original behavior)
            i += 1
            continue

        key = match.group(1)
        value_part = match.group(2).lstrip()  # Remove leading whitespace after =

        value = ""
        was_double_quoted = False
        was_single_quoted = False

        if value_part.startswith('"'):
            was_double_quoted = True
            quote_char = '"'
            remaining = value_part[1:]
            escaped = False
            end_pos = -1
            for j, ch in enumerate(remaining):
                if escaped:
                    escaped = False
                elif ch == '\\':
                    escaped = True
                elif ch == quote_char:
                    end_pos = j
                    break

            if end_pos >= 0:
                value = remaining[:end_pos]
                after_quote = remaining[end_pos + 1:].strip()
            else:
                # Multiline value - continue reading lines
                value = remaining
                i += 1
                start_line = line_number
                while i < len(lines):
                    line = lines[i]
                    line_number = i + 1
                    escaped = False
                    end_pos = -1
                    for j, ch in enumerate(line):
                        if escaped:
                            escaped = False
                        elif ch == '\\':
                            escaped = True
                        elif ch == quote_char:
                            end_pos = j
                            break

                    if end_pos >= 0:
                        value += '\n' + line[:end_pos]
                        break
                    else:
                        value += '\n' + line
                        i += 1
                else:
                    # Reached end of file without closing quote
                    raise EnvParseError(
                        f"Unclosed double-quoted string starting at line {start_line}",
                        file_path,
                        start_line
                    )
        elif value_part.startswith("'"):
            was_single_quoted = True
            quote_char = "'"
            remaining = value_part[1:]
            escaped = False
            end_pos = -1
            for j, ch in enumerate(remaining):
                if escaped:
                    escaped = False
                elif ch == '\\':
                    escaped = True
                elif ch == quote_char:
                    end_pos = j
                    break

            if end_pos >= 0:
                value = remaining[:end_pos]
                after_quote = remaining[end_pos + 1:].strip()
            else:
                # Multiline value - continue reading lines
                value = remaining
                i += 1
                start_line = line_number
                while i < len(lines):
                    line = lines[i]
                    line_number = i + 1
                    escaped = False
                    end_pos = -1
                    for j, ch in enumerate(line):
                        if escaped:
                            escaped = False
                        elif ch == '\\':
                            escaped = True
                        elif ch == quote_char:
                            end_pos = j
                            break

                    if end_pos >= 0:
                        value += '\n' + line[:end_pos]
                        break
                    else:
                        value += '\n' + line
                        i += 1
                else:
                    # Reached end of file without closing quote
                    raise EnvParseError(
                        f"Unclosed single-quoted string starting at line {start_line}",
                        file_path,
                        start_line
                    )
        else:
            # Unquoted - strip inline comments only when # is preceded by whitespace
            # This preserves # in URLs like postgres://user:pass@host:5432/db#fragment
            # Also preserve leading/trailing spaces? Shell behavior: strip trailing, preserve leading
            # Use regex to split on whitespace + #
            value = re.split(r'\s+#', value_part)[0].rstrip()

        # Process escape sequences for double-quoted values
        if was_double_quoted:
            value = _unescape_double_quoted(value)
        # Single-quoted values stay literal (no escape processing)

        # Interpolate variables (using already-processed result dict)
        value = _interpolate_variables(value, result)

        # Handle escaped dollar signs (replace \$ with $)
        value = value.replace('\\$', '$')

        result[key] = value
        i += 1

    return result


def get_env_vars(env_path: Path, example_path: Path) -> tuple[Dict[str, str], Dict[str, str]]:
    """
    Get environment variables from .env and .env.example files.

    Returns:
        Tuple of (env_vars, example_vars) where each is a dict of key -> value

    Raises:
        EnvParseError: If either file contains syntax errors
    """
    env_vars = parse_env_file(env_path)
    example_vars = parse_env_file(example_path)
    return env_vars, example_vars


def get_all_defined_vars(env_path: Path, example_path: Path) -> Set[str]:
    """
    Get all defined variable names from both .env and .env.example files.

    Raises:
        EnvParseError: If either file contains syntax errors
    """
    env_vars, example_vars = get_env_vars(env_path, example_path)
    return set(env_vars.keys()) | set(example_vars.keys())