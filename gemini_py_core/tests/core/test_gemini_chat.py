import pytest
from unittest.mock import MagicMock, AsyncMock

from gemini_py_core.core.gemini_chat import GeminiChat
from gemini_py_core.config.config import Config

@pytest.fixture
def mock_config():
    return Config({"model": "test-chat-model"})

@pytest.fixture
def mock_sdk(mocker):
    """Mocks the underlying google-generativeai SDK."""
    mock_chat_session = MagicMock()
    mock_chat_session.send_message_async = AsyncMock()

    mock_model = MagicMock()
    mock_model.start_chat.return_value = mock_chat_session

    mocker.patch('google.generativeai.GenerativeModel', return_value=mock_model)
    return mock_model, mock_chat_session

def test_gemini_chat_initialization(mock_config, mock_sdk):
    # Arrange
    mock_model, mock_chat_session = mock_sdk
    history = [{"role": "user", "parts": [{"text": "hello"}]}]

    # Act
    chat = GeminiChat(config=mock_config, generation_config={}, history=history)

    # Assert
    mock_model.start_chat.assert_called_once_with(history=history)
    assert chat.chat_session == mock_chat_session

@pytest.mark.asyncio
async def test_gemini_chat_send_message_stream(mock_config, mock_sdk):
    # Arrange
    mock_model, mock_chat_session = mock_sdk

    async def stream_gen():
        yield "chunk"

    mock_chat_session.send_message_async.return_value = stream_gen()

    chat = GeminiChat(config=mock_config, generation_config={}, history=[])
    contents = [{"role": "user", "parts": [{"text": "go"}]}]

    # Act
    stream = await chat.send_message_stream(contents)

    # Assert
    mock_chat_session.send_message_async.assert_awaited_once_with(
        content=contents,
        stream=True
    )

    results = [c async for c in stream]
    assert results == ["chunk"]
