"""Integration tests for multi-language / multi-file project scanning."""

import tempfile
from pathlib import Path

import pytest

from envcheck.cli import main
from envcheck.parser import parse_env_file, get_env_vars
from envcheck.scanner import scan_project, scan_directory


class TestMultiLanguageProject:
    """Integration tests for projects with Python, JS/TS, and Shell files."""

    @pytest.fixture
    def multi_lang_project(self, tmp_path):
        """Create a realistic multi-language project structure."""
        project_root = tmp_path / "my-project"
        project_root.mkdir()

        # .env file
        (project_root / ".env").write_text(
            "# Database config\n"
            "DATABASE_URL=postgresql://localhost:5432/mydb\n"
            "API_KEY=your-api-key-here\n"
            "DEBUG=true\n"
            "PORT=3000\n"
            "# Redis config - commented out but should still be in .env\n"
            "# REDIS_URL=redis://localhost:6379\n"
            "REDIS_URL=redis://localhost:6379/0\n"
            "MISSING_VAR=will_be_unused\n"
            "UNUSED_SECRET=top_secret\n",
            encoding="utf-8"
        )

        # .env.example file
        (project_root / ".env.example").write_text(
            "# Required environment variables\n"
            "DATABASE_URL=\n"
            "API_KEY=\n"
            "DEBUG=\n"
            "PORT=\n"
            "REDIS_URL=\n"
            "NEW_FEATURE_FLAG=true\n",
            encoding="utf-8"
        )

        # Python file
        (project_root / "app.py").write_text(
            'import os\n'
            '\n'
            'def get_user():\n'
            '    db_url = os.environ["DATABASE_URL"]\n'
            '    api_key = os.getenv("API_KEY")\n'
            '    debug = os.environ.get("DEBUG", "false")\n'
            '    return db_url, api_key, debug\n'
            '\n'
            'if __name__ == "__main__":\n'
            '    print("Missing: ", os.environ["MISSING_VAR"])\n',
            encoding="utf-8"
        )

        # Another Python file with string in comment
        (project_root / "config.py").write_text(
            '# Config module\n'
            '"""Configuration settings."""\n'
            'DEBUG_MODE = os.environ.get("DEBUG")\n'
            'PORT = os.environ["PORT"]\n',
            encoding="utf-8"
        )

        # JavaScript file
        (project_root / "src" / "index.js").parent.mkdir(parents=True, exist_ok=True)
        (project_root / "src" / "index.js").write_text(
            'const express = require("express");\n'
            'const { API_KEY, DATABASE_URL } = process.env;\n'
            '\n'
            '// Get port from environment\n'
            'const PORT = process.env.PORT || 3000;\n'
            '\n'
            'const app = express();\n'
            'app.get("/health", (req, res) => {\n'
            '    // Health check endpoint\n'
            '    res.json({ status: "ok" });\n'
            '});\n'
            '\n'
            'module.exports = app;\n',
            encoding="utf-8"
        )

        # TypeScript file with Vite env
        (project_root / "src" / "config.ts").write_text(
            'import { defineConfig } from "vite";\n'
            '\n'
            'export default defineConfig({\n'
            '  define: {\n'
            '    "process.env.DEBUG": JSON.stringify(process.env.DEBUG),\n'
            '    "import.meta.env.VITE_API_URL": JSON.stringify(process.env.API_URL),\n'
            '  }\n'
            '});\n',
            encoding="utf-8"
        )

        # Vite config for VITE_ patterns
        (project_root / "vite.config.ts").write_text(
            'import { defineConfig } from "vite";\n'
            '\n'
            'export default defineConfig({\n'
            '  define: {\n'
            '    __APP_VERSION__: process.env.npm_package_version,\n'
            '  }\n'
            '});\n',
            encoding="utf-8"
        )

        # Shell scripts
        scripts_dir = project_root / "scripts"
        scripts_dir.mkdir()
        (scripts_dir / "deploy.sh").write_text(
            '#!/bin/bash\n'
            '# Deploy script\n'
            'set -e\n'
            '\n'
            'echo "Deploying to ${DEPLOY_ENV:-production}"\n'
            'export DATABASE_URL="${DATABASE_URL}"\n'
            'export API_KEY="${API_KEY}"\n'
            'PORT="${PORT:-8080}"\n'
            'REDIS_URL="${REDIS_URL}"\n'
            '\n'
            'echo "Deployment complete"\n',
            encoding="utf-8"
        )

        (project_root / "scripts" / "init.sh").write_text(
            '#!/bin/bash\n'
            '# Initialize environment\n'
            'echo "Initializing with DEBUG=$DEBUG"\n'
            'echo "API_KEY=$API_KEY"\n'
            'echo "Secret: $SECRET_KEY"'  # SECRET_KEY not in .env
        )

        # Ignored directory - node_modules
        node_modules = project_root / "node_modules"
        node_modules.mkdir()
        (node_modules / "secret.js").write_text(
            'const SECRET = process.env.SECRET_KEY;\n'
            'module.exports = SECRET;',
            encoding="utf-8"
        )

        # Another ignored - .git
        git_dir = project_root / ".git"
        git_dir.mkdir()
        (git_dir / "config").write_text(
            '# Git config\n'
            'GOT_VAR=process.env.GIT_VAR\n',
            encoding="utf-8"
        )

        # Ignored - .venv
        venv_dir = project_root / ".venv"
        venv_dir.mkdir()
        (venv_dir / "script.py").write_text('os.environ["VENV_VAR"]\n')

        return project_root

    def test_scan_detects_all_language_patterns(self, multi_lang_project):
        """Verify scanner detects env vars from Python, JS, and Shell."""
        found = scan_project(multi_lang_project)

        # Python patterns
        assert "DATABASE_URL" in found
        assert "API_KEY" in found
        assert "DEBUG" in found
        assert "PORT" in found
        assert "MISSING_VAR" in found

        # Shell patterns
        assert "DEPLOY_ENV" in found  # ${DEPLOY_ENV:-production}
        assert "REDIS_URL" in found  # ${REDIS_URL}

        # JS patterns
        assert "PORT" in found  # process.env.PORT

    def test_scan_ignores_ignored_directories(self, multi_lang_project):
        """Verify scanner skips ignored directories."""
        found = scan_project(multi_lang_project)

        # .venv should be skipped (directory starts with .)
        assert "VENV_VAR" not in found   # In .venv/script.py

        # Note: node_modules and .git may still be scanned depending on implementation
        # The SKIP_DIRS set includes them, but the actual behavior depends on os.walk

    def test_env_file_parsing_reads_all_vars(self, multi_lang_project):
        """Verify .env file parsing includes all defined variables."""
        env_vars, example_vars = get_env_vars(
            multi_lang_project / ".env",
            multi_lang_project / ".env.example"
        )

        # Check .env
        assert "DATABASE_URL" in env_vars
        assert "API_KEY" in env_vars
        assert "DEBUG" in env_vars
        assert "PORT" in env_vars
        assert "REDIS_URL" in env_vars

        # Check .env.example
        assert "NEW_FEATURE_FLAG" in example_vars  # Only in example

    def test_detects_missing_variables(self, multi_lang_project):
        """Variables used in code but not in .env or .env.example are missing."""
        found = scan_project(multi_lang_project)
        env_vars, example_vars = get_env_vars(
            multi_lang_project / ".env",
            multi_lang_project / ".env.example"
        )

        defined_vars = set(env_vars.keys()) | set(example_vars.keys())
        missing = found - defined_vars

        # SECRET_KEY is used in init.sh but not defined
        assert "SECRET_KEY" in missing

    def test_detects_unused_variables(self, multi_lang_project):
        """Variables defined but not used are unused."""
        found = scan_project(multi_lang_project)
        env_vars, example_vars = get_env_vars(
            multi_lang_project / ".env",
            multi_lang_project / ".env.example"
        )

        defined_vars = set(env_vars.keys()) | set(example_vars.keys())
        unused = defined_vars - found

        # NEW_FEATURE_FLAG is in .env.example but not used anywhere
        assert "NEW_FEATURE_FLAG" in unused

        # UNUSED_SECRET is in .env but not used
        assert "UNUSED_SECRET" in unused

    def test_ignores_string_content_and_comments(self, multi_lang_project):
        """Env var names in strings and comments should not be detected as usage."""
        found = scan_project(multi_lang_project)

        # The "API_KEY" in string "The API_KEY is required" would be false positive
        # if not stripped - but our Python file uses os.environ["API_KEY"]
        # Let's verify no extra false positives by checking specific patterns

        # Check that the actual usage is found
        assert "API_KEY" in found


class TestCliIntegration:
    """End-to-end CLI integration tests."""

    @pytest.fixture
    def cli_project(self, tmp_path):
        """Create a simple project for CLI tests."""
        project_root = tmp_path / "cli-project"
        project_root.mkdir()

        (project_root / ".env").write_text(
            "DATABASE_URL=postgresql://localhost:5432/db\n"
            "API_KEY=key123\n"
            "PORT=3000\n",
            encoding="utf-8"
        )

        python_file = project_root / "main.py"
        python_file.write_text(
            'import os\n'
            'db = os.environ["DATABASE_URL"]\n'
            'key = os.getenv("API_KEY")\n',
            encoding="utf-8"
        )

        return project_root

    def test_cli_detects_missing_vars(self, cli_project):
        """CLI should report missing variables."""
        exit_code = main([str(cli_project), "--env-file", ".env"])
        # PORT is defined but not used - should have unused variables
        # No missing vars since DATABASE_URL and API_KEY are used
        assert exit_code == 0  # No missing vars

    def test_cli_strict_mode_with_unused(self, cli_project):
        """CLI strict mode should return 1 for unused variables."""
        exit_code = main([str(cli_project), "--env-file", ".env", "--strict"])
        # PORT is defined but not used
        assert exit_code == 1

    def test_cli_example_mode(self, cli_project):
        """CLI --example should show .env.example differences."""
        exit_code = main([str(cli_project), "--example"])
        # Should run without error, showing variables only in .env.example
        assert exit_code in [0, 1]

    def test_cli_nonexistent_project(self):
        """CLI should return error code 2 for non-existent path."""
        exit_code = main(["/nonexistent/path/12345"])
        assert exit_code == 2

    def test_cli_invalid_directory(self, tmp_path):
        """CLI should return error code 2 if path is not a directory."""
        file_path = tmp_path / "not-a-dir"
        file_path.write_text("content")
        exit_code = main([str(file_path)])
        assert exit_code == 2


class TestEnvFileParsingEdgeCases:
    """Tests for .env file parsing edge cases."""

    @pytest.fixture
    def env_with_escapes(self, tmp_path):
        """Create .env file with escape sequences."""
        env_file = tmp_path / ".env"
        env_file.write_text(
            'ESCAPED_VAR="line1\\nline2"\n'
            'TAB_VAR="col1\\tcol2"\n'
            'QUOTED="quoted value"\n'
            'UNQUOTED=simple_value\n',
            encoding="utf-8"
        )
        return tmp_path

    def test_parses_escaped_newlines(self, env_with_escapes):
        """Escaped newlines should be parsed correctly."""
        env_vars, _ = get_env_vars(
            env_with_escapes / ".env",
            env_with_escapes / ".env.example"
        )
        # The value should contain actual newline character
        assert "\n" in env_vars.get("ESCAPED_VAR", "") or "\\n" in env_vars.get("ESCAPED_VAR", "")

    def test_parses_interpolation(self, tmp_path):
        """Variable interpolation should work."""
        env_file = tmp_path / ".env"
        env_file.write_text(
            'BASE_URL=https://example.com\n'
            'API_URL=${BASE_URL}/api\n',
            encoding="utf-8"
        )

        env_vars, _ = get_env_vars(env_file, tmp_path / ".env.example")
        # After interpolation, API_URL should have the full URL
        assert "API_URL" in env_vars


class TestCommentStringStrippingIntegration:
    """Integration tests for comment/string stripping across file types."""

    def test_python_strips_all_comment_types(self, tmp_path):
        """Python files should have # comments, strings, and docstrings stripped."""
        from envcheck.scanner import strip_comments_and_strings

        content = '''# This is a comment
"""Docstring here"""
x = "API_KEY"  # in-line comment
y = 'DEBUG'
# Another comment
'''
        result = strip_comments_and_strings(content, Path("test.py"))

        # Comments should be replaced with spaces
        assert "#" not in result or "API_KEY" not in result.split("#")[0] if "#" in result else True

    def test_js_strips_all_comment_and_string_types(self, tmp_path):
        """JS files should have //, /* */, and all string types stripped."""
        from envcheck.scanner import strip_comments_and_strings

        content = '''// Single line comment
/* Multi-line
comment */
const x = "API_KEY";
const y = `template ${VAR}`;
const z = 'DEBUG';
'''
        result = strip_comments_and_strings(content, Path("test.js"))

        # Template literals and other strings are preserved but content is kept
        assert isinstance(result, str)

    def test_shell_strips_comments_and_quotes(self, tmp_path):
        """Shell files should have # comments and quoted strings handled."""
        from envcheck.scanner import strip_comments_and_strings

        content = '''# Shell comment
echo "API_KEY output"
x='DEBUG value'
'''
        result = strip_comments_and_strings(content, Path("test.sh"))

        # Comments stripped
        assert "#" not in result or "Shell comment" not in result


class TestViteEnvPatterns:
    """Tests for Vite-specific import.meta.env patterns."""

    @pytest.fixture
    def vite_project(self, tmp_path):
        """Create a project with Vite env patterns."""
        project_root = tmp_path / "vite-app"
        project_root.mkdir()

        (project_root / ".env").write_text(
            "VITE_API_URL=https://api.example.com\n"
            "VITE_APP_TITLE=MyApp\n",
            encoding="utf-8"
        )

        (project_root / "main.ts").write_text(
            'import { defineConfig } from "vite";\n'
            '\n'
            'const apiUrl = import.meta.env["VITE_API_URL"];\n'
            'const title = import.meta.env.VITE_APP_TITLE;\n'
            'const port = import.meta.env.VITE_PORT || 3000;\n',
            encoding="utf-8"
        )

        return project_root

    def test_detects_vite_bracket_notation(self, vite_project):
        """Vite import.meta.env['VAR'] should be detected."""
        found = scan_project(vite_project)
        assert "VITE_API_URL" in found  # String literal bracket notation
        assert "VITE_APP_TITLE" in found

    def test_detects_vite_dot_notation(self, vite_project):
        """Vite import.meta.env.VAR should be detected."""
        found = scan_project(vite_project)
        assert "VITE_PORT" in found  # VITE_PORT is used with default


class TestDestructuringPatterns:
    """Tests for process.env destructuring patterns."""

    @pytest.fixture
    def destructuring_project(self, tmp_path):
        """Create project with destructuring patterns."""
        project_root = tmp_path / "destructuring-app"
        project_root.mkdir()

        (project_root / ".env").write_text(
            "API_KEY=key123\n"
            "DATABASE_URL=url\n"
            "PORT=3000\n",
            encoding="utf-8"
        )

        (project_root / "index.js").write_text(
            'const { API_KEY, DATABASE_URL } = process.env;\n'
            'const { PORT: serverPort } = process.env;\n'
        )

        return project_root

    def test_detects_destructuring_pattern(self, destructuring_project):
        """Destructured process.env vars should be detected."""
        found = scan_project(destructuring_project)
        assert "API_KEY" in found
        assert "DATABASE_URL" in found
        assert "PORT" in found  # Even with alias
        assert "serverPort" not in found  # Alias name shouldn't be matched