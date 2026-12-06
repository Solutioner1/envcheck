"""Tests for the report module."""

import io
import sys
from unittest.mock import patch

import pytest

from envcheck.report import (
    CheckResult,
    Colors,
    format_var_list,
    print_report,
    check_env_vars,
)


class TestCheckResult:
    """Tests for CheckResult dataclass."""

    def test_creation(self):
        result = CheckResult(
            missing={'VAR1'},
            unused={'VAR2'},
            defined_in_env={'VAR1', 'VAR3'},
            defined_in_example={'VAR2', 'VAR3'},
            used_in_code={'VAR1', 'VAR4'}
        )
        assert result.missing == {'VAR1'}
        assert result.unused == {'VAR2'}
        assert result.defined_in_env == {'VAR1', 'VAR3'}
        assert result.defined_in_example == {'VAR2', 'VAR3'}
        assert result.used_in_code == {'VAR1', 'VAR4'}


class TestColors:
    """Tests for Colors class."""

    def test_disable(self):
        # Save original values
        original_red = Colors.RED
        original_reset = Colors.RESET

        Colors.disable()

        assert Colors.RED == ''
        assert Colors.RESET == ''
        assert Colors.GREEN == ''
        assert Colors.BOLD == ''

        # Restore
        Colors.RED = original_red
        Colors.RESET = original_reset


class TestFormatVarList:
    """Tests for format_var_list function."""

    def test_empty_set(self):
        result = format_var_list(set())
        assert result == '  (none)'

    def test_single_var(self):
        result = format_var_list({'API_KEY'})
        assert 'API_KEY' in result

    def test_multiple_vars_sorted(self):
        Colors.disable()
        result = format_var_list({'Z_VAR', 'A_VAR', 'M_VAR'})
        lines = result.strip().split('\n')
        assert lines[0].strip() == 'A_VAR'
        assert lines[1].strip() == 'M_VAR'
        assert lines[2].strip() == 'Z_VAR'
        Colors.enable()

    def test_custom_indent(self):
        result = format_var_list({'VAR1'}, indent='-> ')
        assert result.startswith('-> VAR1')

    def test_custom_color(self):
        # Ensure colors are enabled
        Colors.enable()
        result = format_var_list({'VAR1'}, color='\033[91m')
        assert '\033[91m' in result
        assert '\033[0m' in result


class TestCheckEnvVars:
    """Tests for check_env_vars function."""

    def test_missing_vars(self):
        result = check_env_vars(
            defined_vars={'API_KEY', 'DEBUG'},
            used_vars={'API_KEY', 'DEBUG', 'SECRET_KEY'},
            env_vars={'API_KEY': 'secret', 'DEBUG': 'true'},
            example_vars={'API_KEY': '', 'DEBUG': 'false'}
        )
        assert result.missing == {'SECRET_KEY'}
        assert result.unused == set()

    def test_unused_vars(self):
        result = check_env_vars(
            defined_vars={'API_KEY', 'DEBUG', 'OLD_VAR'},
            used_vars={'API_KEY', 'DEBUG'},
            env_vars={'API_KEY': 'secret', 'DEBUG': 'true', 'OLD_VAR': 'old'},
            example_vars={'API_KEY': '', 'DEBUG': 'false'}
        )
        assert result.missing == set()
        assert result.unused == {'OLD_VAR'}

    def test_both_missing_and_unused(self):
        result = check_env_vars(
            defined_vars={'API_KEY', 'DEBUG', 'OLD_VAR'},
            used_vars={'API_KEY', 'SECRET_KEY'},
            env_vars={'API_KEY': 'secret', 'DEBUG': 'true', 'OLD_VAR': 'old'},
            example_vars={'API_KEY': '', 'DEBUG': 'false'}
        )
        assert result.missing == {'SECRET_KEY'}
        assert result.unused == {'DEBUG', 'OLD_VAR'}

    def test_all_match(self):
        result = check_env_vars(
            defined_vars={'API_KEY', 'DEBUG'},
            used_vars={'API_KEY', 'DEBUG'},
            env_vars={'API_KEY': 'secret', 'DEBUG': 'true'},
            example_vars={'API_KEY': '', 'DEBUG': 'false'}
        )
        assert result.missing == set()
        assert result.unused == set()


class TestPrintReport:
    """Tests for print_report function."""

    def test_no_issues(self):
        result = CheckResult(
            missing=set(),
            unused=set(),
            defined_in_env={'API_KEY'},
            defined_in_example={'API_KEY'},
            used_in_code={'API_KEY'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        assert exit_code == 0
        assert '✓ All environment variables are properly configured' in output.getvalue()

    def test_missing_vars(self):
        result = CheckResult(
            missing={'SECRET_KEY'},
            unused=set(),
            defined_in_env={'API_KEY'},
            defined_in_example={'API_KEY'},
            used_in_code={'API_KEY', 'SECRET_KEY'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        assert exit_code == 1
        out = output.getvalue()
        assert 'Missing variables' in out
        assert 'SECRET_KEY' in out

    def test_unused_vars_warning(self):
        result = CheckResult(
            missing=set(),
            unused={'OLD_VAR'},
            defined_in_env={'API_KEY', 'OLD_VAR'},
            defined_in_example={'API_KEY', 'OLD_VAR'},
            used_in_code={'API_KEY'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        # Without --strict, unused vars don't cause exit code 1
        assert exit_code == 0
        out = output.getvalue()
        assert 'Unused variables' in out
        assert 'OLD_VAR' in out

    def test_show_example_flag(self):
        result = CheckResult(
            missing=set(),
            unused=set(),
            defined_in_env={'API_KEY', 'ENV_ONLY'},
            defined_in_example={'API_KEY', 'EXAMPLE_ONLY'},
            used_in_code={'API_KEY'}
        )

        output = io.StringIO()
        exit_code = print_report(result, show_example=True, use_color=False, output=output)

        assert exit_code == 0
        out = output.getvalue()
        assert 'only in .env.example' in out
        assert 'EXAMPLE_ONLY' in out
        assert 'only in .env' in out
        assert 'ENV_ONLY' in out

    def test_no_color_flag(self):
        result = CheckResult(
            missing={'SECRET_KEY'},
            unused=set(),
            defined_in_env={'API_KEY'},
            defined_in_example={'API_KEY'},
            used_in_code={'API_KEY', 'SECRET_KEY'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        out = output.getvalue()
        # Should not contain ANSI color codes
        assert '\033[' not in out

    def test_missing_vars_count_in_output(self):
        result = CheckResult(
            missing={'SECRET_KEY', 'API_KEY', 'DEBUG'},
            unused=set(),
            defined_in_env={},
            defined_in_example={},
            used_in_code={'SECRET_KEY', 'API_KEY', 'DEBUG'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        assert exit_code == 1
        out = output.getvalue()
        assert 'Missing variables' in out
        # Should list all 3 missing vars
        assert 'SECRET_KEY' in out
        assert 'API_KEY' in out
        assert 'DEBUG' in out

    def test_unused_vars_count_in_output(self):
        result = CheckResult(
            missing=set(),
            unused={'OLD_VAR', 'DEPRECATED', 'UNUSED'},
            defined_in_env={'OLD_VAR', 'DEPRECATED', 'UNUSED', 'API_KEY'},
            defined_in_example={'OLD_VAR', 'DEPRECATED', 'UNUSED', 'API_KEY'},
            used_in_code={'API_KEY'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        assert exit_code == 0
        out = output.getvalue()
        assert 'Unused variables' in out
        assert 'OLD_VAR' in out
        assert 'DEPRECATED' in out
        assert 'UNUSED' in out

    def test_both_missing_and_unused_summary(self):
        result = CheckResult(
            missing={'MISSING1', 'MISSING2'},
            unused={'UNUSED1', 'UNUSED2'},
            defined_in_env={'UNUSED1', 'UNUSED2', 'API_KEY'},
            defined_in_example={'UNUSED1', 'UNUSED2', 'API_KEY'},
            used_in_code={'MISSING1', 'MISSING2', 'API_KEY'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        assert exit_code == 1
        out = output.getvalue()
        assert 'Missing variables' in out
        assert 'Unused variables' in out
        assert 'MISSING1' in out
        assert 'MISSING2' in out
        assert 'UNUSED1' in out
        assert 'UNUSED2' in out

    def test_clean_output_no_issues(self):
        result = CheckResult(
            missing=set(),
            unused=set(),
            defined_in_env={'API_KEY', 'DEBUG'},
            defined_in_example={'API_KEY', 'DEBUG'},
            used_in_code={'API_KEY', 'DEBUG'}
        )

        output = io.StringIO()
        exit_code = print_report(result, use_color=False, output=output)

        assert exit_code == 0
        out = output.getvalue()
        assert '✓ All environment variables are properly configured' in out
        assert 'Missing' not in out
        assert 'Unused' not in out