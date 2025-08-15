import pytest
from pathlib import Path
import base64

from gemini_py_core.tools.read_file import ReadFileTool, MAX_LINE_LENGTH_TEXT_FILE

# A simple mock config for the tool
class MockConfig:
    pass

@pytest.fixture
def read_file_tool():
    return ReadFileTool(config=MockConfig())

def test_read_text_file_success(tmp_path, read_file_tool):
    # Arrange
    d = tmp_path / "sub"
    d.mkdir()
    p = d / "hello.txt"
    file_content = "Hello World\nSecond Line"
    p.write_text(file_content)

    # Act
    result = read_file_tool.execute({"absolute_path": str(p)})

    # Assert
    assert "error" not in result
    assert result["llm_content"] == file_content
    assert "Read lines 1-2 of 2" in result["return_display"]

def test_read_with_offset_and_limit(tmp_path, read_file_tool):
    # Arrange
    p = tmp_path / "multiline.txt"
    lines = [f"Line {i}\n" for i in range(10)]
    p.write_text("".join(lines))

    # Act
    result = read_file_tool.execute({"absolute_path": str(p), "offset": 2, "limit": 3})

    # Assert
    assert "error" not in result
    expected_content = "Line 2\nLine 3\nLine 4\n"
    assert result["llm_content"] == expected_content
    assert "Read lines 3-5 of 10" in result["return_display"]

def test_read_line_truncation(tmp_path, read_file_tool):
    # Arrange
    p = tmp_path / "longline.txt"
    long_line = "a" * (MAX_LINE_LENGTH_TEXT_FILE + 100)
    p.write_text(long_line)

    # Act
    result = read_file_tool.execute({"absolute_path": str(p)})

    # Assert
    assert "error" not in result
    assert result["llm_content"].endswith("... [truncated]\n")
    assert len(result["llm_content"]) < len(long_line)

def test_read_binary_file(tmp_path, read_file_tool):
    # Arrange
    p = tmp_path / "binary.bin"
    binary_content = b"\x01\x02\x03\x04"
    p.write_bytes(binary_content)

    # Act
    result = read_file_tool.execute({"absolute_path": str(p)})

    # Assert
    assert "error" not in result
    assert result["llm_content"]["inline_data"]["mime_type"] == "application/octet-stream"
    decoded_data = base64.b64decode(result["llm_content"]["inline_data"]["data"])
    assert decoded_data == binary_content

def test_file_not_found(tmp_path, read_file_tool):
    # Arrange
    p = tmp_path / "nonexistent.txt"

    # Act
    result = read_file_tool.execute({"absolute_path": str(p)})

    # Assert
    assert result["error"]["type"] == "FILE_NOT_FOUND"

def test_path_is_directory(tmp_path, read_file_tool):
    # Arrange
    p = tmp_path

    # Act
    result = read_file_tool.execute({"absolute_path": str(p)})

    # Assert
    assert result["error"]["type"] == "IS_DIRECTORY"

def test_invalid_params(read_file_tool):
    # Arrange
    params = {"absolute_path": "/some/path", "offset": -1}

    # Act
    result = read_file_tool.execute(params)

    # Assert
    assert "Invalid parameters" in result["llm_content"]
