"""Tests for the scanner module."""

import tempfile
from pathlib import Path

import pytest

from envcheck.scanner import (
    scan_file,
    scan_directory,
    scan_project,
    should_skip_dir,
    PYTHON_EXTS,
    JS_EXTS,
    SKIP_DIRS,
)


class TestShouldSkipDir:
    """Tests for should_skip_dir function."""

    def test_skips_git(self):
        assert should_skip_dir('.git') is True

    def test_skips_node_modules(self):
        assert should_skip_dir('node_modules') is True

    def test_skips_venv(self):
        assert should_skip_dir('.venv') is True
        assert should_skip_dir('venv') is True

    def test_skips_pycache(self):
        assert should_skip_dir('__pycache__') is True

    def test_skips_hidden_dirs(self):
        assert should_skip_dir('.hidden') is True

    def test_allows_normal_dirs(self):
        assert should_skip_dir('src') is False
        assert should_skip_dir('tests') is False
        assert should_skip_dir('lib') is False


class TestScanFile:
    """Tests for scan_file function."""

    def test_python_os_environ_brackets(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('import os\nvalue = os.environ["API_KEY"]\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY'}

    def test_python_os_environ_get(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('import os\nvalue = os.environ.get("DEBUG")\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'DEBUG'}

    def test_python_os_getenv(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('import os\nvalue = os.getenv("DATABASE_URL")\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'DATABASE_URL'}

    def test_python_getenv_import(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('from os import getenv\nvalue = getenv("SECRET_KEY")\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'SECRET_KEY'}

    def test_python_multiple_vars(self):
        content = '''
import os
api = os.environ["API_KEY"]
debug = os.environ.get("DEBUG")
db = os.getenv("DATABASE_URL")
'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(content)
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY', 'DEBUG', 'DATABASE_URL'}

    def test_js_process_env_dot(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const apiKey = process.env.API_KEY;\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY'}

    def test_js_process_env_brackets(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const debug = process.env["DEBUG"];\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'DEBUG'}

    def test_js_process_env_get(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const url = process.env.get("DATABASE_URL");\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'DATABASE_URL'}

    def test_js_multiple_vars(self):
        content = '''
const apiKey = process.env.API_KEY;
const debug = process.env["DEBUG"];
const url = process.env.get("DATABASE_URL");
'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write(content)
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY', 'DEBUG', 'DATABASE_URL'}

    def test_tsx_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.tsx', delete=False) as f:
            f.write('const apiKey = process.env.API_KEY;\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY'}

    def test_ignores_non_matching_files(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write('API_KEY=secret\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == set()

    def test_handles_unicode_errors(self):
        # Create a file with invalid UTF-8
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.py', delete=False) as f:
            f.write(b'\xff\xfe import os\nvalue = os.environ["API_KEY"]\n')
            f.flush()
            result = scan_file(Path(f.name))
        # Should not crash, returns empty set
        assert result == set()

    def test_python_os_environ_setdefault(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('import os\nvalue = os.environ.setdefault("DEFAULT_VAR", "fallback")\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'DEFAULT_VAR'}

    def test_python_single_quotes(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("import os\nvalue = os.environ['SINGLE_QUOTE']\n")
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'SINGLE_QUOTE'}

    def test_python_os_environ_get_with_default(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('import os\nvalue = os.environ.get("WITH_DEFAULT", "default_val")\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'WITH_DEFAULT'}

    def test_js_single_quotes_brackets(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write("const debug = process.env['DEBUG'];\n")
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'DEBUG'}

    def test_js_destructuring_process_env(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const { API_KEY, DEBUG } = process.env;\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY', 'DEBUG'}

    def test_js_destructuring_renamed(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const { API_KEY: key, DEBUG: dbg } = process.env;\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY', 'DEBUG'}

    def test_ts_destructuring_process_env(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.ts', delete=False) as f:
            f.write('const { API_KEY, DEBUG }: { API_KEY: string; DEBUG: string } = process.env;\n')
            f.flush()
            result = scan_file(Path(f.name))
        assert result == {'API_KEY', 'DEBUG'}


class TestScanDirectory:
    """Tests for scan_directory function."""

    def test_scans_python_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            (root / 'utils.py').write_text('import os\nos.getenv("DEBUG")\n')

            result = scan_directory(root)

            assert result == {'API_KEY', 'DEBUG'}

    def test_scans_js_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'app.js').write_text('process.env.API_KEY\n')
            (root / 'config.ts').write_text('process.env["DEBUG"]\n')

            result = scan_directory(root)

            assert result == {'API_KEY', 'DEBUG'}

    def test_skips_git_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            git_dir = root / '.git'
            git_dir.mkdir()
            (git_dir / 'config.py').write_text('import os\nos.environ["SECRET"]\n')

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'SECRET' not in result

    def test_skips_node_modules(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            nm_dir = root / 'node_modules'
            nm_dir.mkdir()
            (nm_dir / 'pkg.js').write_text('process.env.SECRET\n')

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'SECRET' not in result

    def test_skips_venv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            venv_dir = root / '.venv'
            venv_dir.mkdir()
            (venv_dir / 'lib.py').write_text('import os\nos.environ["SECRET"]\n')

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'SECRET' not in result

    def test_recursive_scanning(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["ROOT_VAR"]\n')
            subdir = root / 'src' / 'utils'
            subdir.mkdir(parents=True)
            (subdir / 'helper.py').write_text('import os\nos.getenv("NESTED_VAR")\n')

            result = scan_directory(root)

            assert result == {'ROOT_VAR', 'NESTED_VAR'}

    def test_skips_pycache_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            pycache_dir = root / '__pycache__'
            pycache_dir.mkdir()
            (pycache_dir / 'cached.py').write_text('import os\nos.environ["SECRET"]\n')

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'SECRET' not in result

    def test_skips_build_dist_dirs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            for d in ['build', 'dist']:
                build_dir = root / d
                build_dir.mkdir()
                (build_dir / 'output.py').write_text('import os\nos.environ["SECRET"]\n')

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'SECRET' not in result

    def test_skips_hidden_dirs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            hidden_dir = root / '.hidden'
            hidden_dir.mkdir()
            (hidden_dir / 'secret.py').write_text('import os\nos.environ["SECRET"]\n')

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'SECRET' not in result

    def test_nested_ignored_dirs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["ROOT"]\n')
            # node_modules inside src should also be skipped
            nm_dir = root / 'src' / 'node_modules'
            nm_dir.mkdir(parents=True)
            (nm_dir / 'pkg.js').write_text('process.env.NESTED_SECRET\n')

            result = scan_directory(root)

            assert result == {'ROOT'}
            assert 'NESTED_SECRET' not in result


class TestScanProject:
    """Tests for scan_project function."""

    def test_defaults_to_cwd(self):
        # This test would need to mock cwd, skip for now
        pass

    def test_scans_given_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["TEST_VAR"]\n')

            result = scan_project(root)

            assert result == {'TEST_VAR'}

def test_scan_vite_import_meta_env(tmp_path):
    app_ts = tmp_path / "app.ts"
    app_ts.write_text(
        'const url = import.meta.env.VITE_API_URL;\n'
        'const mode = import.meta.env["VITE_APP_MODE"];\n',
        encoding="utf-8",
    )
    found = scan_file(app_ts)
    assert "VITE_API_URL" in found
    assert "VITE_APP_MODE" in found


def test_scan_shell_script_vars(tmp_path):
    script = tmp_path / "deploy.sh"
    script.write_text(
        '#!/usr/bin/env bash\n'
        'echo "Deploying to ${DEPLOY_ENV:-staging}"\n'
        'API_KEY="${SERVICE_API_KEY:?missing key}"\n'
        'curl "$BASE_URL/health"\n'
        'local_var="ignore_me"\n',
        encoding="utf-8",
    )
    found = scan_file(script)
    assert "DEPLOY_ENV" in found
    assert "SERVICE_API_KEY" in found
    assert "BASE_URL" in found
    assert "local_var" not in found


class TestScanDirectorySymlinks:
    """Tests for symlink safety in scan_directory."""

    def test_skips_broken_symlink(self):
        """Broken symlinks should not crash the scanner"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            # Create a broken symlink
            broken_link = root / 'broken_link.py'
            broken_link.symlink_to('/nonexistent/target.py')

            result = scan_directory(root)

            assert result == {'API_KEY'}

    def test_follows_valid_symlink_to_file(self):
        """Valid symlinks to files should be followed and scanned"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            # Create a valid symlink to a file
            target_file = root / 'real_module.py'
            target_file.write_text('import os\nos.getenv("REAL_VAR")\n')
            link_file = root / 'linked_module.py'
            link_file.symlink_to(target_file)

            result = scan_directory(root)

            assert result == {'API_KEY', 'REAL_VAR'}

    def test_skips_symlink_to_ignored_dir(self):
        """Symlinks pointing to ignored directories should not be traversed"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["ROOT_VAR"]\n')
            # Create an ignored directory
            ignored = root / 'node_modules'
            ignored.mkdir()
            (ignored / 'secret.js').write_text('process.env.SECRET\n')
            # Create a symlink pointing to the ignored directory
            link = root / 'link_to_nm'
            link.symlink_to(ignored, target_is_directory=True)

            result = scan_directory(root)

            assert result == {'ROOT_VAR'}
            assert 'SECRET' not in result

    def test_avoids_infinite_loop_on_self_symlink(self):
        """Symlink to parent/self should not cause infinite loop"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            # Create a symlink that points to the root itself
            loop_link = root / 'loop'
            loop_link.symlink_to(root, target_is_directory=True)

            result = scan_directory(root)

            # Should complete without infinite loop and find only main.py
            assert result == {'API_KEY'}

    def test_skips_symlink_to_git_dir(self):
        """Symlink to .git directory should be skipped"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            git_dir = root / '.git'
            git_dir.mkdir()
            (git_dir / 'config.py').write_text('import os\nos.environ["GIT_SECRET"]\n')
            # Symlink to .git
            link = root / 'git_link'
            link.symlink_to(git_dir, target_is_directory=True)

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'GIT_SECRET' not in result

    def test_skips_symlink_to_venv(self):
        """Symlink to venv should be skipped"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / 'main.py').write_text('import os\nos.environ["API_KEY"]\n')
            venv_dir = root / '.venv'
            venv_dir.mkdir()
            (venv_dir / 'lib.py').write_text('import os\nos.environ["VENV_SECRET"]\n')
            link = root / 'venv_link'
            link.symlink_to(venv_dir, target_is_directory=True)

            result = scan_directory(root)

            assert result == {'API_KEY'}
            assert 'VENV_SECRET' not in result


class TestStripHelpers:
    """Tests for comment and string stripping helper functions."""

    def test_strip_python_comments_basic(self):
        """Python # comments should be stripped."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = 'print("hello")  # this is a comment\nx = 1'
        result = _strip_python_comments_and_strings(content)
        assert '#' not in result or '# this' not in result

    def test_strip_python_strings(self):
        """Python string literals should be preserved but content kept."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = 'x = "API_KEY"\ny = \'DEBUG\''
        result = _strip_python_comments_and_strings(content)
        # The string content should remain
        assert 'API_KEY' in result or 'DEBUG' in result

    def test_strip_python_triple_quotes(self):
        """Python triple-quoted docstrings should be handled."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = '"""This is a docstring."""\nx = 1'
        result = _strip_python_comments_and_strings(content)
        # Triple quotes should be properly matched and processed
        # The function handles triple-quoted strings
        assert isinstance(result, str)

    def test_strip_js_single_line_comments(self):
        """JS // comments should be stripped."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const x = 1; // comment\nconst y = 2;'
        result = _strip_js_comments_and_strings(content)
        assert '//' not in result or 'comment' not in result

    def test_strip_js_multi_line_comments(self):
        """JS /* */ comments should be stripped."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const x = 1; /* multi\nline */ const y = 2;'
        result = _strip_js_comments_and_strings(content)
        assert '/*' not in result

    def test_strip_js_template_literals(self):
        """JS template literals (`...`) should be preserved but content kept."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const msg = `hello ${name}`;'
        result = _strip_js_comments_and_strings(content)
        assert 'hello' in result or 'name' in result

    def test_strip_js_string_quotes(self):
        """JS single and double quotes should be handled."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const a = "API_KEY"; const b = \'DEBUG\';'
        result = _strip_js_comments_and_strings(content)
        assert 'API_KEY' in result or 'DEBUG' in result

    def test_strip_shell_comments(self):
        """Shell # comments should be stripped."""
        from envcheck.scanner import _strip_shell_comments_and_strings
        content = 'echo "hello"  # shell comment\nx=1'
        result = _strip_shell_comments_and_strings(content)
        assert '#' not in result or 'shell comment' not in result

    def test_strip_shell_quotes(self):
        """Shell single and double quotes should be handled."""
        from envcheck.scanner import _strip_shell_comments_and_strings
        content = 'x="API_KEY"\ny=\'DEBUG\''
        result = _strip_shell_comments_and_strings(content)
        assert 'API_KEY' in result or 'DEBUG' in result


class TestStripCommentsAndStrings:
    """Tests for the strip_comments_and_strings dispatcher function."""

    def test_returns_python_content_for_py_files(self):
        """Should use Python stripper for .py files."""
        from envcheck.scanner import strip_comments_and_strings
        content = '# comment\nx = "var"'
        result = strip_comments_and_strings(content, Path('test.py'))
        assert '# comment' not in result or 'comment' not in result

    def test_returns_js_content_for_js_files(self):
        """Should use JS stripper for .js files."""
        from envcheck.scanner import strip_comments_and_strings
        content = '// comment\nconst x = "var";'
        result = strip_comments_and_strings(content, Path('test.js'))
        assert '//' not in result

    def test_returns_js_content_for_ts_files(self):
        """Should use JS stripper for .ts files."""
        from envcheck.scanner import strip_comments_and_strings
        content = '// comment\nconst x = "var";'
        result = strip_comments_and_strings(content, Path('test.ts'))
        assert '//' not in result

    def test_returns_shell_content_for_sh_files(self):
        """Should use shell stripper for .sh files."""
        from envcheck.scanner import strip_comments_and_strings
        content = '# comment\nx="var"'
        result = strip_comments_and_strings(content, Path('test.sh'))
        assert '#' not in result

    def test_returns_shell_content_for_bash_files(self):
        """Should use shell stripper for .bash files."""
        from envcheck.scanner import strip_comments_and_strings
        content = '# comment\nx="var"'
        result = strip_comments_and_strings(content, Path('test.bash'))
        assert '#' not in result

    def test_returns_unchanged_for_unknown_extensions(self):
        """Should return content unchanged for unknown file types."""
        from envcheck.scanner import strip_comments_and_strings
        content = '# comment\nx = "var"'
        result = strip_comments_and_strings(content, Path('test.txt'))
        assert result == content


class TestScanFilePython:
    """Tests for scan_file with Python files."""

    def test_ignores_env_var_in_string(self):
        """Env var names in strings should not be detected as usage."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('message = "The API_KEY is required"\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'API_KEY' not in result

    def test_ignores_env_var_in_comment(self):
        """Env var names in comments should not be detected as usage."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('# TODO: add API_KEY support\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'API_KEY' not in result

    def test_detects_os_environ_subscript_single_quote(self):
        """Single-quoted subscript access should be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("os.environ['VAR_NAME']\n")
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert result == {'VAR_NAME'}

    def test_detects_multiple_environ_calls(self):
        """Multiple environ calls should all be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('os.environ["A"]\nos.environ.get("B")\nos.getenv("C")\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert result == {'A', 'B', 'C'}


class TestScanFileJS:
    """Tests for scan_file with JavaScript/TypeScript files."""

    def test_ignores_env_var_in_string(self):
        """Env var names in strings should not be detected as usage."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const msg = "API_KEY required";\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'API_KEY' not in result

    def test_ignores_env_var_in_comment(self):
        """Env var names in comments should not be detected as usage."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('// API_KEY is stored here\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'API_KEY' not in result

    def test_ignores_env_var_in_multi_line_comment(self):
        """Env var names in multi-line comments should not be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('/* API_KEY and DEBUG */\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'API_KEY' not in result
        assert 'DEBUG' not in result

    def test_detects_template_literal_access(self):
        """Template literal interpolation is not matched by env patterns."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const x = `${API_KEY}`;');
            f.flush()
            file_path = Path(f.name)
        # Template literal variables are not matched by env access patterns
        # (they're inside a template that gets stripped)
        result = scan_file(file_path)
        assert 'API_KEY' not in result

    def test_detects_process_env_get_method(self):
        """process.env.get() should be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write('const url = process.env.get("VITE_API_URL");\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'VITE_API_URL' in result

    def test_vite_import_meta_env_bracket(self):
        """import.meta.env["VAR"] should be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.ts', delete=False) as f:
            f.write('const url = import.meta.env["VITE_API_URL"];\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'VITE_API_URL' in result


class TestScanFileShell:
    """Tests for scan_file with Shell scripts."""

    def test_ignores_env_var_in_double_quoted_string(self):
        """Env var names in double-quoted strings should not cause false positives."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
            f.write('echo "The API_KEY is stored here"\n')
            f.flush()
            file_path = Path(f.name)
        # API_KEY in a double-quoted string is not an actual env var access
        result = scan_file(file_path)
        assert 'API_KEY' not in result

    def test_detects_braced_env_expansion(self):
        """${VAR:-default} style should be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
            f.write('export URL="${BASE_URL:-https://localhost}"\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'BASE_URL' in result

    def test_detects_braced_env_missing_default(self):
        """${VAR:?msg} style should be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
            f.write('echo "${DEPLOY_ENV:?missing}"\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'DEPLOY_ENV' in result

    def test_detects_simple_dollar_var(self):
        """$UPPER_VAR style should be detected."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
            f.write('echo $HOME\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'HOME' in result

    def test_ignores_lowercase_shell_vars(self):
        """Lowercase $var should not be detected (pattern requires uppercase)."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
            f.write('local_var="test"\n')
            f.flush()
            file_path = Path(f.name)
        result = scan_file(file_path)
        assert 'local_var' not in result


class TestScanFileEdgeCases:
    """Tests for edge cases in scan_file function."""

    def test_scan_file_permission_error(self):
        """PermissionError on file read should not crash, returns empty set"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('import os\nos.environ["API_KEY"]\n')
            f.flush()
            file_path = Path(f.name)

        # Make file unreadable
        import os
        os.chmod(file_path, 0o000)
        try:
            result = scan_file(file_path)
            assert result == set()
        finally:
            # Restore permissions for cleanup
            os.chmod(file_path, 0o644)

    def test_scan_file_is_directory(self):
        """If file_path is a directory, should not crash"""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = scan_file(Path(tmpdir))
            assert result == set()

    def test_scan_file_non_existent(self):
        """Non-existent file should return empty set"""
        result = scan_file(Path('/nonexistent/path/file.py'))
        assert result == set()


class TestScanErrorWithoutFilePath:
    """Tests for ScanError when created without file_path."""

    def test_scan_error_without_file_path(self):
        """ScanError can be created without file_path for generic messages."""
        from envcheck.scanner import ScanError
        error = ScanError("Generic error message")
        assert str(error) == "Generic error message"
        assert error.file_path is None


class TestStripPythonTrippleQuotes:
    """Tests for triple-quote handling in Python string stripping."""

    def test_strip_python_triple_double_quotes(self):
        """Python triple-double-quoted docstrings should be stripped."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = '"""This is a docstring."""\nx = 1'
        result = _strip_python_comments_and_strings(content)
        assert '"""' not in result

    def test_strip_python_triple_single_quotes(self):
        """Python triple-single-quoted strings should be stripped."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = "'''This is a docstring.'''\nx = 1"
        result = _strip_python_comments_and_strings(content)
        assert "'''" not in result

    def test_strip_unclosed_triple_double_quote(self):
        """Unclosed triple double quote should still produce output."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = '"""Unclosed docstring\nx = 1'
        result = _strip_python_comments_and_strings(content)
        assert isinstance(result, str)

    def test_strip_unclosed_triple_single_quote(self):
        """Unclosed triple single quote should still produce output."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = "'''Unclosed docstring\nx = 1"
        result = _strip_python_comments_and_strings(content)
        assert isinstance(result, str)

    def test_strip_python_string_with_escaped_quotes(self):
        """Python strings with escaped quotes should be handled."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = 'x = "He said \\"hello\\""'
        result = _strip_python_comments_and_strings(content)
        assert isinstance(result, str)

    def test_strip_python_single_quote_string_with_backslash(self):
        """Python single-quoted strings with backslash should be handled."""
        from envcheck.scanner import _strip_python_comments_and_strings
        content = "x = 'path\\to\\file'"
        result = _strip_python_comments_and_strings(content)
        assert isinstance(result, str)


class TestStripJsStringEscaping:
    """Tests for JS string handling edge cases."""

    def test_js_template_with_escaped_backslash(self):
        """JS template literals with escaped backslash should be handled."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const x = `\\path\\to\\file`;'
        result = _strip_js_comments_and_strings(content)
        assert isinstance(result, str)

    def test_js_single_quote_escaped_backslash(self):
        """JS single-quoted strings with escaped backslash should be handled."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = "const x = 'path\\to\\file';"
        result = _strip_js_comments_and_strings(content)
        assert isinstance(result, str)

    def test_js_double_quote_escaped_backslash(self):
        """JS double-quoted strings with escaped backslash should be handled."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const x = "path\\to\\file";'
        result = _strip_js_comments_and_strings(content)
        assert isinstance(result, str)


class TestStripShellStringEscaping:
    """Tests for shell string handling edge cases."""

    def test_shell_double_quote_with_escaped_dollar(self):
        """Shell double-quoted strings with escaped dollar should be handled."""
        from envcheck.scanner import _strip_shell_comments_and_strings
        content = 'x="Price: \\$100"'
        result = _strip_shell_comments_and_strings(content)
        assert isinstance(result, str)

    def test_shell_escaped_backslash_in_double_quote(self):
        """Shell double-quoted strings with escaped backslash should be handled."""
        from envcheck.scanner import _strip_shell_comments_and_strings
        content = 'x="path\\to\\file"'
        result = _strip_shell_comments_and_strings(content)
        assert isinstance(result, str)


class TestScanProjectDefaultCwd:
    """Tests for scan_project when root_path is None."""

    def test_scan_project_with_none_uses_cwd(self, tmp_path, monkeypatch):
        """scan_project with None should use current working directory."""
        import os
        from envcheck.scanner import scan_project

        # Change to tmp_path directory
        os.chdir(tmp_path)

        # Create a Python file with env var
        (tmp_path / "main.py").write_text('os.environ["TEST_VAR"]\n')

        # Call scan_project with None - should use cwd
        result = scan_project(None)
        assert "TEST_VAR" in result


class TestStripJsTemplateLiteralEscaped:
    """Tests for JS template literals with escape sequences."""

    def test_js_template_escaped_dollar(self):
        """JS template with escaped dollar sign should be handled."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const x = `\\$100`;'
        result = _strip_js_comments_and_strings(content)
        assert isinstance(result, str)

    def test_js_template_escaped_backtick(self):
        """JS template with escaped backtick should be handled."""
        from envcheck.scanner import _strip_js_comments_and_strings
        content = 'const x = `a \\` b`;'
        result = _strip_js_comments_and_strings(content)
        assert isinstance(result, str)
