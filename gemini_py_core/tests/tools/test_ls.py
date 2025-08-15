import pytest
import os
from unittest.mock import MagicMock, patch
from pathlib import Path
from datetime import datetime

# Import the class from the source file
from gemini_py_core.tools.ls import LsTool
from gemini_py_core.config.config import Config

@pytest.fixture
def mock_fs(mocker):
    """Mocks the file system for consistent testing."""

    # Create a mock file system structure
    mock_files = {
        "/home/user/project": {"type": "dir", "children": ["src", "file1.txt"]},
        "/home/user/project/src": {"type": "dir", "children": ["index.js", "test.spec.js", "a-dir"]},
        "/home/user/project/src/index.js": {"type": "file", "size": 100},
        "/home/user/project/src/test.spec.js": {"type": "file", "size": 150},
        "/home/user/project/src/a-dir": {"type": "dir", "children": []},
        "/home/user/project/file1.txt": {"type": "file", "size": 200},
        "/home/user/project/empty": {"type": "dir", "children": []},
    }

    def mock_path_exists(self):
        return str(self) in mock_files

    def mock_is_dir(self):
        path_str = str(self)
        return path_str in mock_files and mock_files[path_str]["type"] == "dir"

    def mock_iterdir(self):
        path_str = str(self)
        if self.is_dir():
            return [Path(f"{path_str}/{child}") for child in mock_files[path_str]["children"]]
        raise NotADirectoryError

    def mock_stat(self):
        path_str = str(self)
        if path_str in mock_files:
            return MagicMock(
                st_size=mock_files[path_str].get("size", 0),
                st_mtime=datetime.now().timestamp()
            )
        raise FileNotFoundError

    mocker.patch.object(Path, 'exists', mock_path_exists)
    mocker.patch.object(Path, 'is_dir', mock_is_dir)
    mocker.patch.object(Path, 'iterdir', mock_iterdir)
    mocker.patch.object(Path, 'stat', mock_stat)

@pytest.fixture
def ls_tool(mocker):
    """Provides a LsTool instance with a mock config."""
    mock_config = Config({})
    # Mock services that the tool depends on
    mock_file_service = MagicMock()
    mock_file_service.should_ignore_file.return_value = False # Default behavior

    mocker.patch.object(mock_config, 'get_workspace_context', return_value={
        "is_path_within_workspace": lambda path: True
    })
    mocker.patch.object(mock_config, 'get_file_service', return_value=mock_file_service)
    mocker.patch.object(mock_config, 'get_target_dir', return_value=os.getcwd())
    return LsTool(config=mock_config)

def test_list_files_and_dirs(mock_fs, ls_tool):
    """Tests basic listing of files and directories with correct sorting."""
    params = {"path": "/home/user/project/src"}
    result = ls_tool.execute(params)

    lines = result["llm_content"].strip().split('\n')
    # First line is the header
    assert lines[0] == "Directory listing for /home/user/project/src:"
    # Directories should come first, then sorted alphabetically
    assert lines[1] == "[DIR] a-dir"
    assert lines[2] == "index.js"
    assert lines[3] == "test.spec.js"
    assert result["return_display"] == "Listed 3 item(s)."

def test_empty_directory(mock_fs, ls_tool):
    """Tests the output for an empty directory."""
    params = {"path": "/home/user/project/empty"}
    result = ls_tool.execute(params)
    assert result["llm_content"] == "Directory /home/user/project/empty is empty."
    assert result["return_display"] == "Directory is empty."

def test_path_is_not_a_directory(mock_fs, ls_tool):
    """Tests error handling when the path is a file."""
    params = {"path": "/home/user/project/file1.txt"}
    result = ls_tool.execute(params)
    assert "Path is not a directory" in result["llm_content"]
    assert "Path is not a directory" in result["return_display"]

def test_path_does_not_exist(mock_fs, ls_tool):
    """Tests error handling for non-existent paths."""
    params = {"path": "/home/user/project/nonexistent"}
    result = ls_tool.execute(params)
    assert "Directory not found or inaccessible" in result["llm_content"]
    assert "Directory not found or inaccessible" in result["return_display"]

def test_ignore_pattern(mock_fs, ls_tool):
    """Tests the ignore glob pattern functionality."""
    params = {"path": "/home/user/project/src", "ignore": ["*.spec.js"]}
    result = ls_tool.execute(params)
    assert "test.spec.js" not in result["llm_content"]
    assert "index.js" in result["llm_content"]
    assert result["return_display"] == "Listed 2 item(s)."

def test_validation_rejects_relative_path(ls_tool):
    """Tests that relative paths are rejected."""
    params = {"path": "./some/path"}
    result = ls_tool.execute(params)
    assert "Path must be absolute" in result["llm_content"]
    assert "Failed to execute tool" in result["return_display"]

def test_ls_with_file_service_ignore(mock_fs, ls_tool):
    """Tests that ls tool respects the file discovery service."""
    # Arrange
    # Get the mock service from the tool's config
    mock_file_service = ls_tool.config.get_file_service()
    # Configure it to ignore one specific file
    mock_file_service.should_ignore_file.side_effect = lambda path: 'index.js' in path

    params = {"path": "/home/user/project/src"}

    # Act
    result = ls_tool.execute(params)

    # Assert
    assert "index.js" not in result["llm_content"]
    assert "test.spec.js" in result["llm_content"]
    assert "Listed 2 item(s)" in result["return_display"]
