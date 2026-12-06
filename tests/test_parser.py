"""Tests for the parser module."""

import tempfile
from pathlib import Path

import pytest

from envcheck.parser import parse_env_file, get_env_vars, get_all_defined_vars


class TestParseEnvFile:
    """Tests for parse_env_file function."""

    def test_empty_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write('')
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {}

    def test_simple_key_value(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write('API_KEY=secret123\n')
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret123'}

    def test_multiple_variables(self):
        content = '''DB_HOST=localhost
DB_PORT=5432
DEBUG=true'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'DB_HOST': 'localhost', 'DB_PORT': '5432', 'DEBUG': 'true'}

    def test_ignores_comments(self):
        content = '''# This is a comment
API_KEY=secret
# Another comment
DEBUG=true'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret', 'DEBUG': 'true'}

    def test_ignores_blank_lines(self):
        content = '''

API_KEY=secret

DEBUG=true

'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret', 'DEBUG': 'true'}

    def test_handles_export_prefix(self):
        content = '''export API_KEY=secret
export DEBUG=true'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret', 'DEBUG': 'true'}

    def test_handles_double_quotes(self):
        content = 'API_KEY="secret with spaces"'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret with spaces'}

    def test_handles_single_quotes(self):
        content = "API_KEY='secret with spaces'"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret with spaces'}

    def test_handles_escaped_quotes(self):
        content = 'MESSAGE="He said \\"hello\\""'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MESSAGE': 'He said "hello"'}

    def test_handles_empty_value(self):
        content = 'EMPTY_VAR='
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'EMPTY_VAR': ''}

    def test_handles_inline_comments(self):
        content = 'API_KEY=secret # This is a comment'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret'}

    def test_ignores_invalid_lines(self):
        content = '''INVALID LINE
=NO_KEY
123INVALID=value
VALID_KEY=value'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'VALID_KEY': 'value'}

    def test_nonexistent_file(self):
        result = parse_env_file(Path('/nonexistent/path/.env'))
        assert result == {}

    def test_multiline_double_quoted(self):
        content = 'MULTILINE="line1\nline2\nline3"'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MULTILINE': 'line1\nline2\nline3'}

    def test_multiline_single_quoted(self):
        content = "MULTILINE='line1\nline2\nline3'"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MULTILINE': 'line1\nline2\nline3'}

    def test_multiline_actual_newlines_double_quoted(self):
        content = 'MULTILINE="line1\nline2\nline3"'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MULTILINE': 'line1\nline2\nline3'}

    def test_variable_interpolation_brace(self):
        content = '''BASE_URL=https://api.example.com
FULL_URL=${BASE_URL}/v1/users'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'BASE_URL': 'https://api.example.com', 'FULL_URL': 'https://api.example.com/v1/users'}

    def test_variable_interpolation_no_brace(self):
        content = '''BASE_URL=https://api.example.com
FULL_URL=$BASE_URL/v1/users'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'BASE_URL': 'https://api.example.com', 'FULL_URL': 'https://api.example.com/v1/users'}

    def test_variable_interpolation_missing_var(self):
        content = '''FULL_URL=${MISSING_VAR}/v1/users'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'FULL_URL': '/v1/users'}

    def test_variable_interpolation_missing_var_no_brace(self):
        content = '''FULL_URL=$MISSING_VAR/v1/users'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'FULL_URL': '/v1/users'}

    def test_escape_sequences_double_quoted(self):
        content = r'MESSAGE="Line1\nLine2\tTabbed\rReturn\\Backslash\"Quote"'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MESSAGE': 'Line1\nLine2\tTabbed\rReturn\\Backslash"Quote'}

    def test_escape_sequences_single_quoted_literal(self):
        content = r"MESSAGE='Line1\nLine2\tTabbed\rReturn\\Backslash\"Quote'"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        # Single-quoted values are completely literal - no escape processing
        assert result == {'MESSAGE': r'Line1\nLine2\tTabbed\rReturn\\Backslash\"Quote'}

    def test_interpolation_with_escaped_dollar(self):
        content = 'PRICE=\\$100\nAMOUNT=$PRICE'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'PRICE': '$100', 'AMOUNT': '$100'}


class TestGetEnvVars:
    """Tests for get_env_vars function."""

    def test_both_files_exist(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / '.env'
            example_path = Path(tmpdir) / '.env.example'

            env_path.write_text('API_KEY=secret\nDEBUG=true')
            example_path.write_text('API_KEY=\nDEBUG=false\nSECRET_KEY=')

            env_vars, example_vars = get_env_vars(env_path, example_path)

            assert env_vars == {'API_KEY': 'secret', 'DEBUG': 'true'}
            assert example_vars == {'API_KEY': '', 'DEBUG': 'false', 'SECRET_KEY': ''}

    def test_only_env_exists(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / '.env'
            example_path = Path(tmpdir) / '.env.example'

            env_path.write_text('API_KEY=secret')

            env_vars, example_vars = get_env_vars(env_path, example_path)

            assert env_vars == {'API_KEY': 'secret'}
            assert example_vars == {}

    def test_only_example_exists(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / '.env'
            example_path = Path(tmpdir) / '.env.example'

            example_path.write_text('API_KEY=')

            env_vars, example_vars = get_env_vars(env_path, example_path)

            assert env_vars == {}
            assert example_vars == {'API_KEY': ''}


class TestGetAllDefinedVars:
    """Tests for get_all_defined_vars function."""

    def test_combines_both_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / '.env'
            example_path = Path(tmpdir) / '.env.example'

            env_path.write_text('API_KEY=secret\nDEBUG=true')
            example_path.write_text('API_KEY=\nSECRET_KEY=')

            result = get_all_defined_vars(env_path, example_path)

            assert result == {'API_KEY', 'DEBUG', 'SECRET_KEY'}