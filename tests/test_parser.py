"""Tests for the parser module."""

import tempfile
from pathlib import Path

import pytest

from envcheck.parser import parse_env_file, get_env_vars, get_all_defined_vars, EnvParseError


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

    # Phase 2 edge cases
    def test_export_prefix_with_whitespace(self):
        """export with varying whitespace"""
        content = 'export  API_KEY=secret\n\t export DEBUG=true\n'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret', 'DEBUG': 'true'}

    def test_inline_comment_unquoted_preserves_hash_in_url(self):
        """Unquoted values: inline comment stripped, but # in URL kept if no space before"""
        content = 'DATABASE_URL=postgres://user:pass@host:5432/db#fragment\nAPI_KEY=secret # comment'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'DATABASE_URL': 'postgres://user:pass@host:5432/db#fragment', 'API_KEY': 'secret'}

    def test_hash_inside_double_quotes_preserved(self):
        """# inside double quotes should be preserved"""
        content = 'MESSAGE="Hello #world"\nAPI_KEY="secret#value"'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MESSAGE': 'Hello #world', 'API_KEY': 'secret#value'}

    def test_hash_inside_single_quotes_preserved(self):
        """# inside single quotes should be preserved"""
        content = "MESSAGE='Hello #world'\nAPI_KEY='secret#value'"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MESSAGE': 'Hello #world', 'API_KEY': 'secret#value'}

    def test_empty_quoted_values(self):
        """Empty double and single quoted values"""
        content = 'EMPTY_DOUBLE=""\nEMPTY_SINGLE=\'\''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'EMPTY_DOUBLE': '', 'EMPTY_SINGLE': ''}

    def test_whitespace_around_equals(self):
        """Various whitespace around ="""
        content = 'KEY1 =value1\nKEY2= value2\nKEY3 = value3\nKEY4\t=\tvalue4'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'KEY1': 'value1', 'KEY2': 'value2', 'KEY3': 'value3', 'KEY4': 'value4'}

    def test_multiline_with_actual_newlines_in_quotes(self):
        """Multiline quoted values with actual newlines in file (not escaped)"""
        content = '''MULTILINE="line1
line2
line3"'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MULTILINE': 'line1\nline2\nline3'}

    def test_multiline_single_quoted_actual_newlines(self):
        """Multiline single-quoted values with actual newlines"""
        content = """MULTILINE='line1
line2
line3'"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MULTILINE': 'line1\nline2\nline3'}

    def test_escaped_backslash_in_double_quotes(self):
        """Escaped backslash \\ in double quotes"""
        content = r'PATH="C:\\Users\\Name"'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'PATH': 'C:\\Users\\Name'}

    def test_escaped_single_quote_in_double_quotes(self):
        """Escaped single quote inside double quotes"""
        content = 'MESSAGE="It\\\'s working"'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'MESSAGE': "It's working"}

    def test_interpolation_chain(self):
        """Chain of interpolations: A -> B -> C"""
        content = '''A=first
B=${A}_second
C=${B}_third'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'A': 'first', 'B': 'first_second', 'C': 'first_second_third'}

    def test_interpolation_self_reference_empty(self):
        """Self-referencing variable becomes empty (not infinite loop)"""
        content = 'VAR=${VAR}'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'VAR': ''}

    def test_value_with_leading_trailing_spaces_in_quotes(self):
        """Spaces inside quotes should be preserved"""
        content = 'KEY="  spaced  "'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'KEY': '  spaced  '}

    def test_value_without_quotes_leading_trailing_spaces_stripped(self):
        """Unquoted values should have both leading and trailing spaces stripped"""
        content = 'KEY=  value  '
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        # Typical .env behavior: strip both leading and trailing whitespace from unquoted values
        assert result == {'KEY': 'value'}

    def test_export_with_quoted_values(self):
        """export with quoted values"""
        content = 'export API_KEY="secret"\nexport DEBUG=\'true\''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'API_KEY': 'secret', 'DEBUG': 'true'}


class TestParseEnvFileErrors:
    """Tests for parse_env_file error handling."""

    def test_unclosed_double_quote_raises_error(self):
        """Unclosed double-quoted string should raise EnvParseError"""
        content = 'KEY="unclosed quote'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed double-quoted string" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_unclosed_single_quote_raises_error(self):
        """Unclosed single-quoted string should raise EnvParseError"""
        content = "KEY='unclosed quote"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed single-quoted string" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_unclosed_multiline_double_quote_raises_error(self):
        """Unclosed multiline double-quoted string should raise EnvParseError with start line"""
        content = '''MULTILINE="line1
line2
line3'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed double-quoted string starting at line 1" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_unclosed_multiline_single_quote_raises_error(self):
        """Unclosed multiline single-quoted string should raise EnvParseError with start line"""
        content = """MULTILINE='line1
line2
line3"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed single-quoted string starting at line 1" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_invalid_variable_name_raises_error(self):
        """Invalid variable name (starting with number) should raise EnvParseError"""
        content = '123INVALID=value'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Invalid variable name" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_invalid_variable_name_with_special_chars_raises_error(self):
        """Invalid variable name with special chars should raise EnvParseError"""
        content = 'INVALID-KEY=value'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Invalid variable name" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_invalid_syntax_is_ignored(self):
        """Invalid syntax (no =) should be silently ignored (original behavior)"""
        content = 'NOT_A_VALID_LINE\nVALID_KEY=value'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            result = parse_env_file(Path(f.name))
        assert result == {'VALID_KEY': 'value'}

    def test_error_includes_file_path(self):
        """Error message should include file path"""
        content = 'KEY="unclosed'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert f.name in str(exc_info.value)

    def test_env_parse_error_without_line_number(self):
        """EnvParseError without line_number should format message correctly"""
        error = EnvParseError("Test error message", Path("/tmp/test.env"))
        assert str(error) == "/tmp/test.env: Test error message"
        assert error.line_number is None

    def test_env_parse_error_with_line_number(self):
        """EnvParseError with line_number should include line in message"""
        error = EnvParseError("Test error", Path("/tmp/test.env"), line_number=5)
        assert str(error) == "/tmp/test.env:5: Test error"
        assert error.line_number == 5


class TestParseEnvFileMultilineUnclosed:
    """Tests for multiline unclosed quote error paths."""

    def test_multiline_unclosed_double_quote_in_middle(self):
        """Unclosed double-quoted string spanning multiple lines should raise error with start line"""
        content = 'KEY="line1\nline2\nline3'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed double-quoted string starting at line 1" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_multiline_unclosed_single_quote_in_middle(self):
        """Unclosed single-quoted string spanning multiple lines should raise error with start line"""
        content = "KEY='line1\nline2\nline3"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed single-quoted string starting at line 1" in str(exc_info.value)
        assert exc_info.value.line_number == 1

    def test_multiline_unclosed_double_quote_starts_on_line2(self):
        """Unclosed multiline double-quoted string starting on line 2"""
        content = 'VALID=value\nKEY="line2\nline3'
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed double-quoted string starting at line 2" in str(exc_info.value)
        assert exc_info.value.line_number == 2

    def test_multiline_unclosed_single_quote_starts_on_line2(self):
        """Unclosed multiline single-quoted string starting on line 2"""
        content = "VALID=value\nKEY='line2\nline3"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(content)
            f.flush()
            with pytest.raises(EnvParseError) as exc_info:
                parse_env_file(Path(f.name))
        assert "Unclosed single-quoted string starting at line 2" in str(exc_info.value)
        assert exc_info.value.line_number == 2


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