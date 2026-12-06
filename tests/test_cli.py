"""Tests for the CLI module."""

import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from envcheck.cli import main, create_parser


class TestCreateParser:
    """Tests for create_parser function."""

    def test_parser_creation(self):
        parser = create_parser()
        assert parser.prog == 'envcheck'

    def test_default_path(self):
        parser = create_parser()
        args = parser.parse_args([])
        assert args.path == '.'

    def test_custom_path(self):
        parser = create_parser()
        args = parser.parse_args(['/custom/path'])
        assert args.path == '/custom/path'

    def test_env_file_option(self):
        parser = create_parser()
        args = parser.parse_args(['--env-file', 'custom.env'])
        assert args.env_file == 'custom.env'

    def test_example_file_option(self):
        parser = create_parser()
        args = parser.parse_args(['--example-file', 'custom.example'])
        assert args.example_file == 'custom.example'

    def test_example_flag(self):
        parser = create_parser()
        args = parser.parse_args(['--example'])
        assert args.example is True

    def test_strict_flag(self):
        parser = create_parser()
        args = parser.parse_args(['--strict'])
        assert args.strict is True

    def test_no_color_flag(self):
        parser = create_parser()
        args = parser.parse_args(['--no-color'])
        assert args.no_color is True


class TestMain:
    """Tests for main function."""

    def test_nonexistent_path(self):
        with patch('sys.stderr', new_callable=MagicMock) as mock_stderr:
            exit_code = main(['/nonexistent/path'])

        assert exit_code == 2

    def test_success_no_env_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('print("hello")\n')

            exit_code = main([tmpdir])

            # No env files, no vars used = success
            assert exit_code == 0

    def test_missing_variable(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["MISSING_VAR"]\n')
            # No .env file

            exit_code = main([tmpdir])

            assert exit_code == 1

    def test_missing_variable_with_env_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["MISSING_VAR"]\n')
            (root / '.env').write_text('OTHER_VAR=value\n')

            exit_code = main([tmpdir])

            assert exit_code == 1

    def test_all_variables_defined(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY=secret\n')

            exit_code = main([tmpdir])

            assert exit_code == 0

    def test_unused_variable_warning(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('print("hello")\n')
            (root / '.env').write_text('UNUSED_VAR=value\n')

            exit_code = main([tmpdir])

            # Without --strict, unused vars don't cause exit code 1
            assert exit_code == 0

    def test_unused_variable_strict_mode(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('print("hello")\n')
            (root / '.env').write_text('UNUSED_VAR=value\n')

            exit_code = main([tmpdir, '--strict'])

            assert exit_code == 1

    def test_js_file_scanning(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'app.js').write_text('const key = process.env.API_KEY;\n')
            (root / '.env').write_text('API_KEY=secret\n')

            exit_code = main([tmpdir])

            assert exit_code == 0

    def test_missing_in_js_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'app.js').write_text('const key = process.env.MISSING_KEY;\n')
            (root / '.env').write_text('OTHER_KEY=value\n')

            exit_code = main([tmpdir])

            assert exit_code == 1

    def test_skips_node_modules(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY=secret\n')
            nm = root / 'node_modules'
            nm.mkdir()
            (nm / 'pkg.js').write_text('process.env.SECRET_KEY\n')

            exit_code = main([tmpdir])

            assert exit_code == 0

    def test_skips_git_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY=secret\n')
            git = root / '.git'
            git.mkdir()
            (git / 'config.py').write_text('import os\nos.environ["SECRET"]\n')

            exit_code = main([tmpdir])

            assert exit_code == 0

    def test_skips_venv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY=secret\n')
            venv = root / '.venv'
            venv.mkdir()
            (venv / 'lib.py').write_text('import os\nos.environ["SECRET"]\n')

            exit_code = main([tmpdir])

            assert exit_code == 0

    def test_example_flag_shows_differences(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY=secret\nENV_ONLY=value\n')
            (root / '.env.example').write_text('API_KEY=\nEXAMPLE_ONLY=\n')

            exit_code = main([tmpdir, '--example'])

            assert exit_code == 0

    def test_no_color_flag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["MISSING"]\n')

            # Capture stdout
            import io
            import sys
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()

            try:
                exit_code = main([tmpdir, '--no-color'])
                output = sys.stdout.getvalue()
            finally:
                sys.stdout = old_stdout

            assert exit_code == 1
            # Should not contain ANSI codes
            assert '\033[' not in output

    def test_version_flag(self):
        with pytest.raises(SystemExit) as exc_info:
            main(['--version'])
        assert exc_info.value.code == 0

    def test_strict_mode_missing_vars(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["MISSING_VAR"]\n')
            # No .env file

            exit_code = main([tmpdir, '--strict'])

            assert exit_code == 1

    def test_strict_mode_unused_vars(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('print("hello")\n')
            (root / '.env').write_text('UNUSED_VAR=value\n')

            exit_code = main([tmpdir, '--strict'])

            assert exit_code == 1

    def test_custom_env_file_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / 'custom.env').write_text('API_KEY=secret\n')

            exit_code = main([tmpdir, '--env-file', 'custom.env'])

            assert exit_code == 0

    def test_custom_example_file_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY=secret\n')
            (root / 'custom.example').write_text('API_KEY=\n')

            exit_code = main([tmpdir, '--example-file', 'custom.example'])

            assert exit_code == 0

    def test_invalid_env_file_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            # Non-existent env file

            exit_code = main([tmpdir, '--env-file', 'nonexistent.env'])

            assert exit_code == 1  # Missing variable since env file not found

    def test_multiple_missing_vars_exit_code(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\na = os.environ["VAR1"]\nb = os.environ["VAR2"]\n')
            # No .env file

            exit_code = main([tmpdir])

            assert exit_code == 1

    def test_help_flag(self):
        import io
        import sys
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            with pytest.raises(SystemExit) as exc_info:
                main(['--help'])
            output = sys.stdout.getvalue()
        finally:
            sys.stdout = old_stdout

        assert exc_info.value.code == 0
        assert 'envcheck' in output
        assert '--strict' in output
        assert '--example' in output

    def test_invalid_path_is_file_not_dir(self):
        """Exit code 2 when path exists but is a file, not a directory"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            file_path = root / 'somefile.txt'
            file_path.write_text('content')

            exit_code = main([str(file_path)])

            assert exit_code == 2

    def test_env_parse_error_exit_code_3(self):
        """Exit code 3 when .env file has parse error (unclosed quote)"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY="unclosed quote\n')

            exit_code = main([tmpdir])

            assert exit_code == 3

    def test_env_example_parse_error_exit_code_3(self):
        """Exit code 3 when .env.example file has parse error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('API_KEY=secret\n')
            (root / '.env.example').write_text('API_KEY="unclosed\n')

            exit_code = main([tmpdir])

            assert exit_code == 3

    def test_invalid_variable_name_in_env_exit_code_3(self):
        """Exit code 3 when .env has invalid variable name"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / '.env').write_text('123INVALID=value\n')

            exit_code = main([tmpdir])

            assert exit_code == 3

    def test_env_parse_error_includes_line_number(self):
        """Parse error should include line number in error message"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            # Error on line 2
            (root / '.env').write_text('VALID=value\nINVALID="unclosed\n')

            import io
            import sys
            old_stderr = sys.stderr
            sys.stderr = io.StringIO()
            try:
                exit_code = main([tmpdir])
                error_output = sys.stderr.getvalue()
            finally:
                sys.stderr = old_stderr

            assert exit_code == 3
            assert 'line 2' in error_output.lower() or '2:' in error_output