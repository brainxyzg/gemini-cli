import pytest
from pathlib import Path
from unittest.mock import AsyncMock

from gemini_py_core.tools.write_file import WriteFileTool
from gemini_py_core.config.config import Config

@pytest.fixture
def mock_config(mocker):
    config = Config({})
    mocker.patch.object(config, 'get_gemini_client', return_value=AsyncMock())
    return config

@pytest.fixture
def write_file_tool(mock_config):
    return WriteFileTool(config=mock_config)

@pytest.mark.asyncio
async def test_write_file_create_new(tmp_path, write_file_tool, mocker):
    # Arrange
    p = tmp_path / "new_file.txt"
    content = "hello new file"
    params = {"file_path": str(p), "content": content}

    # Mock the corrector to return the content unchanged
    mocker.patch(
        'gemini_py_core.tools.write_file.ensure_correct_file_content',
        new_callable=AsyncMock,
        return_value=content
    )

    # Act
    result = await write_file_tool.execute(params)

    # Assert
    assert "error" not in result
    assert p.read_text() == content
    assert "Successfully created" in result["llm_content"]

@pytest.mark.asyncio
async def test_write_file_overwrite_existing(tmp_path, write_file_tool, mocker):
    # Arrange
    p = tmp_path / "existing_file.txt"
    p.write_text("original content")
    new_content = "new content"
    params = {"file_path": str(p), "content": new_content}

    # Mock the corrector to return the new content
    mocker.patch(
        'gemini_py_core.tools.write_file.ensure_correct_edit',
        new_callable=AsyncMock,
        return_value={"params": {"new_string": new_content}}
    )

    # Act
    result = await write_file_tool.execute(params)

    # Assert
    assert "error" not in result
    assert p.read_text() == new_content
    assert "Successfully overwrote" in result["llm_content"]

@pytest.mark.asyncio
async def test_write_file_path_is_dir(tmp_path, write_file_tool):
    # Arrange
    p = tmp_path
    params = {"file_path": str(p), "content": "some content"}

    # Act
    result = await write_file_tool.execute(params)

    # Assert
    assert "error" in result
    assert "Path is a directory" in result["error"]["message"]
