import pytest
from pathlib import Path
import time
import os

from gemini_py_core.tools.glob import GlobTool

class MockConfig:
    pass

@pytest.fixture
def glob_tool():
    return GlobTool(config=MockConfig())

@pytest.fixture
def search_dir(tmp_path):
    """Creates a directory structure for testing glob."""
    root = tmp_path / "project"
    root.mkdir()

    (root / "a.txt").write_text("a")
    time.sleep(0.02) # Ensure different mtime
    (root / "b.md").write_text("b")
    time.sleep(0.02)

    sub = root / "src"
    sub.mkdir()
    (sub / "c.txt").write_text("c")

    # Set older modification time for a.txt to test sorting
    older_time = time.time() - 2 * 24 * 60 * 60 # 2 days ago
    os.utime(str(root / "a.txt"), (older_time, older_time))

    return root

def test_glob_simple_match(search_dir, glob_tool):
    # Act
    result = glob_tool.execute({
        "pattern": "*.txt",
        "path": str(search_dir)
    })

    # Assert
    assert "error" not in result
    assert "Found 1 matching file(s)" in result["return_display"]
    assert str(search_dir / "a.txt") in result["llm_content"]

def test_glob_recursive_match(search_dir, glob_tool):
    # Act
    result = glob_tool.execute({
        "pattern": "**/*.txt",
        "path": str(search_dir)
    })

    # Assert
    assert "error" not in result
    assert "Found 2 matching file(s)" in result["return_display"]
    assert str(search_dir / "a.txt") in result["llm_content"]
    assert str(search_dir / "src" / "c.txt") in result["llm_content"]

def test_glob_sorting(search_dir, glob_tool):
    # Act
    result = glob_tool.execute({
        "pattern": "**/*",
        "path": str(search_dir)
    })

    # Assert
    assert "error" not in result
    content = result["llm_content"]

    # c.txt is newest, then b.md, then a.txt is oldest
    pos_c = content.find("c.txt")
    pos_b = content.find("b.md")
    pos_a = content.find("a.txt")

    # Newest files (c, b) should appear first
    assert pos_c < pos_a
    assert pos_b < pos_a
    # Between recent files, newest (c) comes before older recent (b)
    assert pos_c < pos_b

def test_glob_no_matches(search_dir, glob_tool):
    # Act
    result = glob_tool.execute({
        "pattern": "*.nonexistent",
        "path": str(search_dir)
    })

    # Assert
    assert "error" not in result
    assert "No files found" in result["llm_content"]
