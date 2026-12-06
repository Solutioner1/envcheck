"""Reporting functionality for envcheck."""

import sys
from typing import Set, Dict, List, Optional
from dataclasses import dataclass


@dataclass
class CheckResult:
    """Result of environment variable check."""
    missing: Set[str]          # Used in code but not defined in .env/.env.example
    unused: Set[str]           # Defined in .env/.env.example but not used in code
    defined_in_env: Set[str]   # Variables defined in .env
    defined_in_example: Set[str]  # Variables defined in .env.example
    used_in_code: Set[str]     # Variables used in source code


class Colors:
    """ANSI color codes for terminal output."""
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    RESET = '\033[0m'

    # Store original values for reset
    _ORIGINALS = {
        'RED': '\033[91m',
        'GREEN': '\033[92m',
        'YELLOW': '\033[93m',
        'BLUE': '\033[94m',
        'MAGENTA': '\033[95m',
        'CYAN': '\033[96m',
        'BOLD': '\033[1m',
        'RESET': '\033[0m',
    }

    @classmethod
    def disable(cls):
        """Disable colors by setting all to empty strings."""
        cls.RED = cls.GREEN = cls.YELLOW = cls.BLUE = ''
        cls.MAGENTA = cls.CYAN = cls.BOLD = cls.RESET = ''

    @classmethod
    def enable(cls):
        """Re-enable colors by restoring original values."""
        for attr, value in cls._ORIGINALS.items():
            setattr(cls, attr, value)

    @classmethod
    def get_reset(cls) -> str:
        """Get the reset code, respecting disabled state."""
        return cls.RESET


def format_var_list(vars_set: Set[str], color: str = '', indent: str = '  ') -> str:
    """Format a set of variables as a colored list."""
    if not vars_set:
        return f"{indent}(none)"
    sorted_vars = sorted(vars_set)
    reset = Colors.get_reset()
    lines = [f"{indent}{color}{var}{reset}" for var in sorted_vars]
    return '\n'.join(lines)


def print_report(
    result: CheckResult,
    show_example: bool = False,
    use_color: bool = True,
    output: Optional[object] = None
) -> int:
    """
    Print a formatted report of the environment variable check.

    Returns:
        Exit code: 0 if no issues, 1 if missing or (strict mode) unused vars found
    """
    if output is None:
        output = sys.stdout

    if not use_color:
        Colors.disable()

    def print_line(line: str = ''):
        print(line, file=output)

    has_issues = False

    # Missing variables (used in code but not defined)
    if result.missing:
        has_issues = True
        print_line(f"{Colors.RED}{Colors.BOLD}✗ Missing variables (used in code, not in .env/.env.example):{Colors.RESET}")
        print_line(format_var_list(result.missing, Colors.RED))
        print_line()

    # Unused variables (defined but not used)
    if result.unused:
        print_line(f"{Colors.YELLOW}{Colors.BOLD}⚠ Unused variables (defined but not used in code):{Colors.RESET}")
        print_line(format_var_list(result.unused, Colors.YELLOW))
        print_line()

    # Show example variables if requested
    if show_example:
        example_only = result.defined_in_example - result.defined_in_env
        if example_only:
            print_line(f"{Colors.BLUE}{Colors.BOLD}ℹ Variables only in .env.example:{Colors.RESET}")
            print_line(format_var_list(example_only, Colors.BLUE))
            print_line()

        env_only = result.defined_in_env - result.defined_in_example
        if env_only:
            print_line(f"{Colors.MAGENTA}{Colors.BOLD}ℹ Variables only in .env (not in .env.example):{Colors.RESET}")
            print_line(format_var_list(env_only, Colors.MAGENTA))
            print_line()

    # Summary
    if not has_issues and not result.unused:
        print_line(f"{Colors.GREEN}{Colors.BOLD}✓ All environment variables are properly configured!{Colors.RESET}")

    # Return exit code: 1 if missing vars found, or if unused vars and strict mode
    # Note: strict mode handling is done in cli.py
    if result.missing:
        return 1
    return 0


def check_env_vars(
    defined_vars: Set[str],
    used_vars: Set[str],
    env_vars: Dict[str, str],
    example_vars: Dict[str, str]
) -> CheckResult:
    """
    Compare defined and used environment variables.

    Args:
        defined_vars: All variables defined in .env or .env.example
        used_vars: Variables found in source code
        env_vars: Variables from .env file
        example_vars: Variables from .env.example file

    Returns:
        CheckResult with missing, unused, and categorized variables
    """
    missing = used_vars - defined_vars
    unused = defined_vars - used_vars

    return CheckResult(
        missing=missing,
        unused=unused,
        defined_in_env=set(env_vars.keys()),
        defined_in_example=set(example_vars.keys()),
        used_in_code=used_vars
    )