import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from gemini_py_core.tools.edit import EditTool
from gemini_py_core.config.config import Config

@pytest.fixture
def mock_config(mocker):
    """Mocks the config and the GeminiClient it provides."""
    config = Config({})
    # The edit tool now needs a client from the config
    mocker.patch.object(config, 'get_gemini_client', return_value=AsyncMock())
    return config

@pytest.fixture
def edit_tool(mock_config):
    return EditTool(config=mock_config)

@pytest.mark.asyncio
async def test_edit_simple_replace(tmp_path, edit_tool, mocker):
    # Arrange
    p = tmp_path / "test.txt"
    p.write_text("Hello world, this is a test.")
    params = {"file_path": str(p), "old_string": "world", "new_string": "Python"}

    # Mock the corrector to return the params unchanged
    mocker.patch(
        'gemini_py_core.tools.edit.ensure_correct_edit',
        new_callable=AsyncMock,
        return_value={"params": params, "occurrences": 1}
    )

    # Act
    result = await edit_tool.execute(params)

    # Assert
    assert "error" not in result
    assert p.read_text() == "Hello Python, this is a test."
    assert "Successfully modified" in result["llm_content"]

@pytest.mark.asyncio
async def test_edit_create_new_file(tmp_path, edit_tool, mocker):
    # Arrange
    p = tmp_path / "new_file.txt"
    params = {"file_path": str(p), "old_string": "", "new_string": "This is a new file."}

    # The corrector is not called for new files, so no mock needed here.

    # Act
    result = await edit_tool.execute(params)

    # Assert
    assert "error" not in result
    assert p.exists()
    assert p.read_text() == "This is a new file."
    assert "Created new file" in result["llm_content"]

@pytest.mark.asyncio
async def test_edit_string_not_found_after_correction(tmp_path, edit_tool, mocker):
    # Arrange
    p = tmp_path / "notfound.txt"
    p.write_text("hello world")
    params = {"file_path": str(p), "old_string": "goodbye", "new_string": "farewell"}

    # Mock the corrector to indicate it also couldn't find a match
    mocker.patch(
        'gemini_py_core.tools.edit.ensure_correct_edit',
        new_callable=AsyncMock,
        return_value={"params": params, "occurrences": 0}
    )

    # Act
    result = await edit_tool.execute(params)

    # Assert
    assert "error" in result
    assert "even after AI correction" in result["error"]["message"]
