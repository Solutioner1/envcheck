"""Cross-platform tests for line endings, encoding, and OS-specific paths."""

import tempfile
from pathlib import Path

import pytest

from envcheck.parser import parse_env_file, get_env_vars
from envcheck.scanner import scan_file, strip_comments_and_strings


class TestLineEndingHandling:
    """Tests for CRLF vs LF line ending handling."""

    def test_env_file_with_crlf_line_endings(self, tmp_path):
        """CRLF line endings in .env files should be parsed correctly."""
        env_file = tmp_path / ".env"
        content = "DATABASE_URL=postgresql://localhost:5432/db\r\nAPI_KEY=my-key\r\n"
        env_file.write_text(content, encoding="utf-8")

        result = parse_env_file(env_file)
        assert "DATABASE_URL" in result
        assert "API_KEY" in result
        assert result["DATABASE_URL"] == "postgresql://localhost:5432/db"
        assert result["API_KEY"] == "my-key"

    def test_env_file_with_lf_line_endings(self, tmp_path):
        """LF line endings in .env files should work correctly."""
        env_file = tmp_path / ".env"
        content = "DATABASE_URL=postgresql://localhost:5432/db\nAPI_KEY=my-key\n"
        env_file.write_text(content, encoding="utf-8")

        result = parse_env_file(env_file)
        assert "DATABASE_URL" in result
        assert "API_KEY" in result

    def test_mixed_line_endings_env_file(self, tmp_path):
        """Mixed CRLF and LF should be handled."""
        env_file = tmp_path / ".env"
        content = "DATABASE_URL=value1\r\nAPI_KEY=value2\nPORT=3000\r\n"
        env_file.write_text(content, encoding="utf-8")

        result = parse_env_file(env_file)
        assert result["DATABASE_URL"] == "value1"
        assert result["API_KEY"] == "value2"
        assert result["PORT"] == "3000"

    def test_python_file_with_crlf(self, tmp_path):
        """Python files with CRLF line endings should scan correctly."""
        py_file = tmp_path / "app.py"
        content = 'import os\r\ndb = os.environ["DATABASE_URL"]\r\n'
        py_file.write_text(content, encoding="utf-8")

        result = scan_file(py_file)
        assert "DATABASE_URL" in result

    def test_javascript_file_with_crlf(self, tmp_path):
        """JavaScript files with CRLF line endings should scan correctly."""
        js_file = tmp_path / "app.js"
        content = 'const db = process.env.DATABASE_URL;\r\n'
        js_file.write_text(content, encoding="utf-8")

        result = scan_file(js_file)
        assert "DATABASE_URL" in result

    def test_shell_file_with_crlf(self, tmp_path):
        """Shell files with CRLF line endings should scan correctly."""
        sh_file = tmp_path / "deploy.sh"
        content = '#!/bin/bash\r\ndb="${DATABASE_URL}"\r\n'
        sh_file.write_text(content, encoding="utf-8")

        result = scan_file(sh_file)
        assert "DATABASE_URL" in result


class TestUtf8Handling:
    """Tests for UTF-8 character handling."""

    def test_env_file_with_unicode_values(self, tmp_path):
        """Unicode values in .env files should be preserved."""
        env_file = tmp_path / ".env"
        content = """DATABASE_URL=postgresql://localhost:5432/db
GREETING=Hello, 世界! 🌍
CITY=Montréal
SPECIAL=café
"""
        env_file.write_text(content, encoding="utf-8")

        result = parse_env_file(env_file)
        assert result["GREETING"] == "Hello, 世界! 🌍"
        assert result["CITY"] == "Montréal"
        assert result["SPECIAL"] == "café"

    def test_source_file_with_unicode_in_strings(self, tmp_path):
        """Unicode characters in source file strings should not cause errors."""
        py_file = tmp_path / "app.py"
        content = '''# Comment with unicode: 日本語
def greet():
    return "Hello, 世界! 🌍"  # Unicode string
'''
        py_file.write_text(content, encoding="utf-8")

        result = scan_file(py_file)
        # Should not crash, result should be empty set (no env vars in this code)
        assert isinstance(result, set)

    def test_source_file_with_unicode_comments(self, tmp_path):
        """Unicode in comments should be stripped for env var detection."""
        py_file = tmp_path / "app.py"
        # Comment mentions ENV_VAR but it's not actually used
        content = '''# This file uses ENV_VAR for something
x = "ENV_VAR"  # Not actually accessing it
'''
        py_file.write_text(content, encoding="utf-8")

        result = scan_file(py_file)
        # ENV_VAR in strings/comments should not be detected as usage
        assert "ENV_VAR" not in result


class TestWindowsPathHandling:
    """Tests for Windows-style path handling via pathlib.Path."""

    def test_scan_file_with_pathlib_path(self, tmp_path):
        """pathlib.Path should work correctly for file scanning."""
        py_file = tmp_path / "app.py"
        py_file.write_text('import os\nos.environ["VAR_A"]\n')

        # Use Path object (cross-platform)
        result = scan_file(py_file)
        assert "VAR_A" in result

    def test_scan_directory_with_pathlib_path(self, tmp_path):
        """scan_project should work with Path objects."""
        from envcheck.scanner import scan_project

        project = tmp_path / "myproject"
        project.mkdir()

        (project / ".env").write_text("TEST_VAR=value\n")

        py_file = project / "main.py"
        py_file.write_text('import os\nos.environ["TEST_VAR"]\n')

        result = scan_project(project)
        assert "TEST_VAR" in result

    def test_nested_path_with_submodules(self, tmp_path):
        """Deeply nested paths should work correctly."""
        from envcheck.scanner import scan_project

        project = tmp_path / "deep" / "nested" / "project"
        project.mkdir(parents=True)

        (project / "config.py").write_text('os.environ["DEEP_VAR"]\n')

        result = scan_project(project)
        assert "DEEP_VAR" in result


class TestSymlinkEdgeCases:
    """Tests for symlink handling edge cases."""

    def test_symlink_handling_graceful_skip(self, tmp_path):
        """Symlinks should be handled gracefully on all platforms."""
        from envcheck.scanner import scan_file

        project = tmp_path / "project"
        project.mkdir()

        # Create a regular file
        regular_file = project / "regular.py"
        regular_file.write_text('os.environ["REGULAR_VAR"]\n')

        # Try to create a symlink (may fail on Windows without perms)
        symlink_path = project / "symlink.py"
        try:
            if hasattr(symlink_path, 'symlink_to'):
                symlink_path.symlink_to(regular_file)
                result = scan_file(symlink_path)
                assert "REGULAR_VAR" in result
        except OSError:
            # Symlinks may not be supported on Windows without admin rights
            pass

    def test_broken_symlink_does_not_crash(self, tmp_path):
        """Broken symlinks should not crash the scanner."""
        from envcheck.scanner import scan_file

        project = tmp_path / "project"
        project.mkdir()

        symlink_path = project / "broken_link.py"
        try:
            symlink_path.symlink_to("/nonexistent/file.py")
        except OSError:
            # Symlinks may not be supported
            pytest.skip("Symlinks not supported on this platform")

        # Should not crash
        result = scan_file(symlink_path)
        assert result == set()

    def test_symlink_to_venv_skipped(self, tmp_path):
        """Symlinks to venv directories should be skipped."""
        from envcheck.scanner import scan_directory

        project = tmp_path / "project"
        project.mkdir()

        # Create a regular file
        (project / "main.py").write_text('os.environ["REAL_VAR"]\n')

        # Create .venv with a file
        venv_dir = project / ".venv"
        venv_dir.mkdir()
        (venv_dir / "secret.py").write_text('os.environ["VENV_VAR"]\n')

        # Try to create symlink from project to venv
        venv_link = project / "lib_link"
        try:
            if hasattr(venv_link, 'symlink_to'):
                venv_link.symlink_to(venv_dir, target_is_directory=True)
        except OSError:
            pytest.skip("Symlinks not supported")

        result = scan_directory(project)
        # VENV_VAR should not be found (in skipped .venv)
        assert "VENV_VAR" not in result


class TestCrossPlatformDirnames:
    """Tests for directory name handling across platforms."""

    def test_hidden_directory_skipped(self, tmp_path):
        """Hidden directories (starting with .) should be skipped."""
        from envcheck.scanner import scan_directory

        project = tmp_path / "project"
        project.mkdir()

        (project / "main.py").write_text('os.environ["MAIN_VAR"]\n')

        hidden_dir = project / ".hidden"
        hidden_dir.mkdir()
        (hidden_dir / "hidden.py").write_text('os.environ["HIDDEN_VAR"]\n')

        result = scan_directory(project)
        assert "MAIN_VAR" in result
        assert "HIDDEN_VAR" not in result

    def test_case_sensitive_extension_detection(self, tmp_path):
        """File extension detection should be case-insensitive."""
        from envcheck.scanner import scan_file

        project = tmp_path / "project"
        project.mkdir()

        # Test uppercase extensions
        py_file = project / "app.PY"
        py_file.write_text('os.environ["UPPER_PY"]\n')

        result = scan_file(py_file)
        assert "UPPER_PY" in result

        js_file = project / "app.JS"
        js_file.write_text('process.env["UPPER_JS"]\n')

        result = scan_file(js_file)
        assert "UPPER_JS" in result

    def test_case_sensitive_env_file_parsing(self, tmp_path):
        """Environment variable names should preserve case."""
        env_file = tmp_path / ".env"
        env_file.write_text("MY_VAR=value\n", encoding="utf-8")

        result = parse_env_file(env_file)
        assert "MY_VAR" in result
        assert "my_var" not in result


class TestEmptyAndMissingFiles:
    """Tests for empty files and missing files across platforms."""

    def test_empty_source_file(self, tmp_path):
        """Empty source files should not crash the scanner."""
        py_file = tmp_path / "empty.py"
        py_file.write_text("", encoding="utf-8")

        result = scan_file(py_file)
        assert result == set()

    def test_missing_file_returns_empty_set(self, tmp_path):
        """Missing files should return empty set, not crash."""
        missing = tmp_path / "nonexistent.py"
        result = scan_file(missing)
        assert result == set()

    def test_empty_env_file(self, tmp_path):
        """Empty .env file should parse without error."""
        env_file = tmp_path / ".env"
        env_file.write_text("", encoding="utf-8")

        result = parse_env_file(env_file)
        assert result == {}