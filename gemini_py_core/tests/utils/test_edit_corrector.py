import pytest
from unittest.mock import AsyncMock, MagicMock

from gemini_py_core.utils.edit_corrector import (
    count_occurrences,
    unescape_string_for_gemini_bug,
    correct_old_string_mismatch,
    ensure_correct_edit
)

def test_count_occurrences():
    assert count_occurrences("hello world hello", "hello") == 2
    assert count_occurrences("aaaaa", "aa") == 2 # non-overlapping
    assert count_occurrences("test", "goodbye") == 0
    assert count_occurrences("test", "") == 0

def test_unescape_string_for_gemini_bug():
    assert unescape_string_for_gemini_bug("hello\\\\nworld") == "hello\\nworld"
    assert unescape_string_for_gemini_bug('hello \\"world\\"') == 'hello "world"'
    assert unescape_string_for_gemini_bug("C:\\\\Users\\\\Test") == "C:\\Users\\Test"

@pytest.mark.asyncio
async def test_correct_old_string_mismatch_success(mocker):
    # Arrange
    mock_client = AsyncMock()
    mock_client.generate_json.return_value = {"corrected_target_snippet": "corrected snippet"}

    # Act
    result = await correct_old_string_mismatch(mock_client, "file content", "problem snippet")

    # Assert
    assert result == "corrected snippet"
    mock_client.generate_json.assert_awaited_once()

@pytest.mark.asyncio
async def test_ensure_correct_edit_no_correction_needed():
    # Arrange
    mock_client = AsyncMock()
    file_content = "some content here"
    params = {"file_path": "/f", "old_string": "content", "new_string": "text"}

    # Act
    result = await ensure_correct_edit(params["file_path"], file_content, params, mock_client)

    # Assert
    assert result["occurrences"] == 1
    assert result["params"]["old_string"] == "content"
    mock_client.generate_json.assert_not_called()

@pytest.mark.asyncio
async def test_ensure_correct_edit_with_llm_correction(mocker):
    # Arrange
    # Mock the inner LLM calls within the corrector
    mocker.patch(
        'gemini_py_core.utils.edit_corrector.correct_old_string_mismatch',
        new_callable=AsyncMock,
        return_value="corrected old"
    )
    mocker.patch(
        'gemini_py_core.utils.edit_corrector.correct_new_string',
        new_callable=AsyncMock,
        return_value="corrected new"
    )

    mock_client = MagicMock() # Not actually called, since we mock the functions that use it

    file_content = "some corrected old content"
    # The initial old_string doesn't exist, triggering the correction logic
    params = {"file_path": "/f", "old_string": "wrong old", "new_string": "wrong new"}

    # Act
    result = await ensure_correct_edit(params["file_path"], file_content, params, mock_client)

    # Assert
    assert result["occurrences"] == 1
    assert result["params"]["old_string"] == "corrected old"
    assert result["params"]["new_string"] == "corrected new"
