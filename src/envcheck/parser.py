"""Parser for .env and .env.example files."""

import re
from pathlib import Path
from typing import Dict, Set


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
    """
    result = {}

    if not file_path.exists():
        return result

    content = file_path.read_text(encoding="utf-8")

    # First pass: parse raw key-value pairs, handling multiline quoted values
    # We need to process the content as a whole to handle multiline values
    lines = content.splitlines()
    i = 0
    raw_vars = {}  # Store raw values before interpolation

    while i < len(lines):
        line = lines[i]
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
        match = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$', stripped)
        if not match:
            i += 1
            continue

        key = match.group(1)
        value_part = match.group(2)

        # Handle quoted values that may span multiple lines
        value = ""
        if value_part.startswith('"') or value_part.startswith("'"):
            quote_char = value_part[0]
            # Check if the closing quote is on the same line
            # Find the closing quote that's not escaped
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
                # Value is on single line
                value = remaining[:end_pos]
                # Check for inline comment after closing quote
                after_quote = remaining[end_pos + 1:].strip()
                if after_quote.startswith('#'):
                    pass  # Ignore comment
            else:
                # Multiline value - continue reading lines
                value = remaining
                i += 1
                while i < len(lines):
                    line = lines[i]
                    # Find closing quote in this line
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
            # Unquoted value - take until comment or end of line
            value = value_part.split('#')[0].rstrip()

        # Store raw value (will process escapes and interpolation later)
        raw_vars[key] = value
        i += 1

    # Second pass: process escape sequences and interpolation
    # Process in order of definition so earlier vars can be referenced by later ones
    for key, raw_value in raw_vars.items():
        # Determine if value was double-quoted (for escape processing)
        # We need to track this - for simplicity, check if original had double quotes
        # Actually, we should process based on whether it was quoted with " or '
        # Let's re-parse to get quote info, or track it during first pass
        # For now, we'll do a simpler approach: process escapes for all values that came from double quotes
        # But we don't track that easily. Let's modify approach.
        pass

    # Re-do with better tracking
    result = {}
    i = 0
    lines = content.splitlines()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped.startswith('#'):
            i += 1
            continue

        export_match = re.match(r'^\s*export\s+', stripped)
        if export_match:
            stripped = stripped[export_match.end():]

        match = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$', stripped)
        if not match:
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
                value = remaining
                i += 1
                while i < len(lines):
                    line = lines[i]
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
                value = remaining
                i += 1
                while i < len(lines):
                    line = lines[i]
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
    """
    env_vars = parse_env_file(env_path)
    example_vars = parse_env_file(example_path)
    return env_vars, example_vars


def get_all_defined_vars(env_path: Path, example_path: Path) -> Set[str]:
    """
    Get all defined variable names from both .env and .env.example files.
    """
    env_vars, example_vars = get_env_vars(env_path, example_path)
    return set(env_vars.keys()) | set(example_vars.keys())