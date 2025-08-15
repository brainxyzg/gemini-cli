import pytest
from pathlib import Path
import hashlib
import shlex

from gemini_py_core.utils import paths

@pytest.fixture
def mock_home(mocker):
    """Mocks pathlib.Path.home() for consistent test results."""
    mock_home_path = Path("/home/user")
    mocker.patch.object(Path, 'home', return_value=mock_home_path)
    return mock_home_path

def test_tildeify_path(mock_home):
    # Test path within home directory
    p_inside = mock_home / "project" / "file.txt"
    assert paths.tildeify_path(p_inside) == "~/project/file.txt"

    # Test path outside home directory
    p_outside = Path("/var/log/sys.log")
    assert paths.tildeify_path(p_outside) == "/var/log/sys.log"

    # Test the home directory itself
    assert paths.tildeify_path(mock_home) == "~/"

def test_make_relative():
    root = Path("/home/user/project")
    target_inside = root / "src" / "main.py"
    assert paths.make_relative(target_inside, root) == "src/main.py"

    target_same = root
    assert paths.make_relative(target_same, root) == "."

    target_outside = Path("/home/user/other/file")
    # On non-windows, relative_to will raise ValueError. The function should catch it.
    # On windows, it might produce a path starting with `..`.
    # Our implementation falls back to the absolute path in case of ValueError.
    import os
    if os.name != 'nt':
        assert paths.make_relative(target_outside, root) == str(target_outside)

def test_escape_path():
    path_with_spaces = "/path with/a space"
    assert paths.escape_path(path_with_spaces) == shlex.quote(path_with_spaces)

    path_with_special_chars = "/path/to/(file);&.txt"
    assert paths.escape_path(path_with_special_chars) == shlex.quote(path_with_special_chars)

def test_get_project_hash():
    project_root = "/my/project"
    expected_hash = hashlib.sha256(project_root.encode('utf-8')).hexdigest()
    assert paths.get_project_hash(project_root) == expected_hash

def test_get_project_temp_dir(mock_home):
    project_root = "/my/project"
    project_hash = paths.get_project_hash(project_root)
    expected_path = mock_home / ".gemini" / "tmp" / project_hash
    assert paths.get_project_temp_dir(project_root) == expected_path

def test_get_user_commands_dir(mock_home):
    expected_path = mock_home / ".gemini" / "commands"
    assert paths.get_user_commands_dir() == expected_path

def test_get_project_commands_dir():
    project_root = "/my/project"
    expected_path = Path(project_root) / ".gemini" / "commands"
    assert paths.get_project_commands_dir(project_root) == expected_path
