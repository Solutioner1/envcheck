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