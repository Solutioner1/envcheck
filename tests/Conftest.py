import sys

import pytest


def pytest_collection_modifyitems(config, items):
    """Skip tests that cannot work on Windows."""
    if sys.platform != "win32":
        return
    skip = pytest.mark.skip(
        reason="chmod 0o000 does not block reads on Windows"
    )
    for item in items:
        if item.name == "test_scan_file_permission_error":
            item.add_marker(skip)
