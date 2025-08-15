import pytest
from unittest.mock import MagicMock, AsyncMock

from gemini_py_core.core.turn import Turn, GeminiEventType

@pytest.mark.asyncio
async def test_turn_run_success(mocker):
    # Arrange
    async def mock_chat_stream():
        # Mock a response chunk from the SDK
        mock_chunk = MagicMock()
        mock_chunk.text = "hello"
        yield mock_chunk

    mock_chat = MagicMock()
    mock_chat.send_message_stream = AsyncMock(return_value=mock_chat_stream())

    turn = Turn(chat=mock_chat, prompt_id="test-turn")
    request_contents = [{"role": "user", "parts": [{"text": "hi"}]}]

    # Act
    events = [event async for event in turn.run(request_contents)]

    # Assert
    mock_chat.send_message_stream.assert_awaited_once_with(contents=request_contents)

    assert len(events) == 2 # Content and Finished
    assert events[0]["type"] == GeminiEventType.Content
    assert events[0]["value"] == "hello"
    assert events[1]["type"] == GeminiEventType.Finished
