import pytest
from pathlib import Path
import re

from gemini_py_core.tools.grep import GrepTool

class MockConfig:
    pass

@pytest.fixture
def grep_tool():
    return GrepTool(config=MockConfig())

@pytest.fixture
def search_dir(tmp_path):
    """Creates a directory structure for testing grep."""
    root = tmp_path / "project"
    root.mkdir()

    (root / "file1.txt").write_text("Hello World\nfind me here\nthird line")
    (root / "file2.md").write_text("nothing to see")

    sub = root / "src"
    sub.mkdir()
    (sub / "main.py").write_text("import os\ndef find_me():\n  pass")

    ignored_dir = root / ".git"
    ignored_dir.mkdir()
    (ignored_dir / "config").write_text("should not find_me")

    return root

def test_grep_simple_match(search_dir, grep_tool):
    # Act
    result = grep_tool.execute({
        "pattern": "find me",
        "path": str(search_dir)
    })

    # Assert
    assert "error" not in result
    assert "Found 1 match(es)" in result["return_display"]
    assert "File: file1.txt" in result["llm_content"]
    assert "L2: find me here" in result["llm_content"]
    assert "src/main.py" not in result["llm_content"]

def test_grep_case_insensitive(search_dir, grep_tool):
    # Act
    result = grep_tool.execute({
        "pattern": "HELLO WORLD",
        "path": str(search_dir)
    })

    # Assert
    assert "error" not in result
    assert "Found 1 match(es)" in result["return_display"]
    assert "File: file1.txt" in result["llm_content"]
    assert "L1: Hello World" in result["llm_content"]

def test_grep_include_glob(search_dir, grep_tool):
    # Act
    result = grep_tool.execute({
        "pattern": "find_me",
        "path": str(search_dir),
        "include": "*.py"
    })

    # Assert
    assert "error" not in result
    assert "Found 1 match(es)" in result["return_display"]
    assert "File: src/main.py" in result["llm_content"]
    assert "file1.txt" not in result["llm_content"]

def test_grep_no_matches(search_dir, grep_tool):
    # Act
    result = grep_tool.execute({
        "pattern": "nonexistent_pattern",
        "path": str(search_dir)
    })

    # Assert
    assert "error" not in result
    assert "No matches found" in result["return_display"]

def test_grep_ignored_dir(search_dir, grep_tool):
    # Act
    result = grep_tool.execute({
        "pattern": "find_me",
        "path": str(search_dir)
    })

    # Assert
    # Should find 1 match in non-ignored files, and not the one in .git/
    assert "Found 1 match(es)" in result["return_display"]
    assert ".git" not in result["llm_content"]

def test_grep_invalid_regex(search_dir, grep_tool):
    # Act
    result = grep_tool.execute({
        "pattern": "[",
        "path": str(search_dir)
    })

    # Assert
    assert "error" in result
    assert "Invalid parameters: Invalid regular expression" in result["error"]["message"]
