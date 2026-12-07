"""Command-line interface for envcheck."""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .parser import get_env_vars, get_all_defined_vars, EnvParseError
from .scanner import scan_project
from .report import check_env_vars, print_report, CheckResult


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(
        prog='envcheck',
        description='Check environment variables in code against .env files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  envcheck                    # Check current directory
  envcheck /path/to/project   # Check specific project
  envcheck --example          # Show .env.example differences
  envcheck --strict           # Treat unused vars as errors (exit code 1)
  envcheck --no-color         # Disable colored output
        """
    )

    parser.add_argument(
        'path',
        nargs='?',
        default='.',
        help='Project root directory to scan (default: current directory)'
    )

    parser.add_argument(
        '--env-file',
        default='.env',
        help='Path to .env file (default: .env in project root)'
    )

    parser.add_argument(
        '--example-file',
        default='.env.example',
        help='Path to .env.example file (default: .env.example in project root)'
    )

    parser.add_argument(
        '--example',
        action='store_true',
        help='Show variables only in .env.example or only in .env'
    )

    parser.add_argument(
        '--strict',
        action='store_true',
        help='Exit with code 1 if unused variables are found'
    )

    parser.add_argument(
        '--no-color',
        action='store_true',
        help='Disable colored output'
    )

    parser.add_argument(
        '-v', '--version',
        action='version',
        version='%(prog)s 0.3.0'
    )

    parser.add_argument(
        '--json',
        action='store_true',
        help='Output results as JSON for CI/CD integration'
    )

    parser.add_argument(
        '--config',
        default='.envcheck.toml',
        help='Path to config file (default: .envcheck.toml in project root)'
    )

    return parser


def _load_config(config_path: Path) -> dict:
    """Load configuration from .envcheck.toml file."""
    if not config_path.exists():
        return {}

    try:
        import tomllib
    except ImportError:
        import tomli as tomllib

    with open(config_path, 'rb') as f:
        return tomllib.load(f)


def main(args: Optional[list] = None) -> int:
    """
    Main entry point for the CLI.

    Returns:
        Exit code: 0 on success, 1 on missing/unused (with --strict) variables
                   2 on invalid path, 3 on .env parse error
    """
    parser = create_parser()
    parsed = parser.parse_args(args)

    # Resolve paths
    project_root = Path(parsed.path).resolve()
    env_path = project_root / parsed.env_file
    example_path = project_root / parsed.example_file
    config_path = project_root / parsed.config

    # Load config file
    config = _load_config(config_path)

    # Merge config with CLI args (CLI takes precedence)
    skip_dirs = config.get('skip_dirs', [])
    skip_patterns = config.get('skip_patterns', [])
    exclude_vars = set(config.get('exclude_vars', []))

    # Check if project root exists
    if not project_root.exists():
        if parsed.json:
            print(json.dumps({"error": f"Project root '{project_root}' does not exist"}), file=sys.stderr)
        else:
            print(f"Error: Project root '{project_root}' does not exist", file=sys.stderr)
        return 2

    if not project_root.is_dir():
        if parsed.json:
            print(json.dumps({"error": f"Project root '{project_root}' is not a directory"}), file=sys.stderr)
        else:
            print(f"Error: Project root '{project_root}' is not a directory", file=sys.stderr)
        return 2

    # Parse .env and .env.example files with error handling
    try:
        env_vars, example_vars = get_env_vars(env_path, example_path)
        defined_vars = get_all_defined_vars(env_path, example_path)
    except EnvParseError as e:
        if parsed.json:
            print(json.dumps({"error": f"Error parsing .env file: {e}"}), file=sys.stderr)
        else:
            print(f"Error parsing .env file: {e}", file=sys.stderr)
        return 3

    # Scan source code for env var usage
    used_vars = scan_project(project_root, extra_skip_dirs=skip_dirs, skip_patterns=skip_patterns)

    # Apply exclude_vars from config
    if exclude_vars:
        used_vars = used_vars - exclude_vars
        defined_vars = defined_vars - exclude_vars

    # Compare and generate report
    result = check_env_vars(defined_vars, used_vars, env_vars, example_vars)

    # JSON output for CI/CD
    if parsed.json:
        output = {
            "missing": sorted(result.missing),
            "unused": sorted(result.unused),
            "defined_in_env": sorted(result.defined_in_env),
            "defined_in_example": sorted(result.defined_in_example),
            "used_in_code": sorted(result.used_in_code),
            "exit_code": 0
        }
        if result.missing:
            output["exit_code"] = 1
        if parsed.strict and result.unused:
            output["exit_code"] = 1
        print(json.dumps(output, indent=2))
        return output["exit_code"]

    # Print report
    exit_code = print_report(
        result,
        show_example=parsed.example,
        use_color=not parsed.no_color
    )

    # Apply strict mode: treat unused as errors
    if parsed.strict and result.unused:
        exit_code = 1

    return exit_code


if __name__ == '__main__':
    sys.exit(main())