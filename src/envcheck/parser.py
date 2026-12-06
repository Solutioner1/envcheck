"""Parser for .env and .env.example files."""

import re
from pathlib import Path
from typing import Dict, Set


def parse_env_file(file_path: Path) -> Dict[str, str]:
    """
    Parse a .env or .env.example file and return a dictionary of key-value pairs.

    Ignores comments (lines starting with #) and blank lines.
    Handles quoted values and exports.
    """
    result = {}

    if not file_path.exists():
        return result

    content = file_path.read_text(encoding="utf-8")

    # Pattern to match KEY=VALUE lines, handling:
    # - Optional 'export ' prefix
    # - Optional quotes (single or double) around value
    # - Comments after value (but not in quoted values)
    # - Empty values
    pattern = re.compile(
        r'^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*'
        r'(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'|([^#\s]*))'
        r'(?:\s*#.*)?\s*$'
    )

    for line_num, line in enumerate(content.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue

        match = pattern.match(line)
        if match:
            key = match.group(1)
            # Value is in group 2 (double quoted), 3 (single quoted), or 4 (unquoted)
            value = match.group(2) or match.group(3) or match.group(4) or ""
            # Unescape escaped characters in quoted values
            if match.group(2) or match.group(3):
                value = value.replace('\\"', '"').replace("\\'", "'").replace('\\\\', '\\')
            result[key] = value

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