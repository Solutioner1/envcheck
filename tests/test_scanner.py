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
