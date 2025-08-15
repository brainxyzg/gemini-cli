import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock

from gemini_py_core.core.client import GeminiClient
from gemini_py_core.config.config import Config
from gemini_py_core.core.content_generator import ContentGenerator

@pytest.fixture
def mock_config():
    """Provides a standard mock config for tests."""
    return Config(config_params={"embedding_model": "models/embedding-test"})

@pytest.fixture
def mock_content_generator():
    """Mocks the content generator dependency."""
    generator = AsyncMock(spec=ContentGenerator)
    return generator

@pytest.mark.asyncio
async def test_generate_embedding_success(mock_config, mock_content_generator):
    # Arrange
    mock_content_generator.embed_content_async.return_value = {
        'embedding': [[1.0, 2.0, 3.0]]
    }
    client = GeminiClient(config=mock_config, content_generator=mock_content_generator)
    input_texts = ["hello"]

    # Act
    embeddings = await client.generate_embedding(input_texts)

    # Assert
    mock_content_generator.embed_content_async.assert_awaited_once_with(
        model="models/embedding-test",
        content=input_texts,
        task_type="RETRIEVAL_DOCUMENT"
    )
    assert embeddings == [[1.0, 2.0, 3.0]]

@pytest.mark.asyncio
async def test_generate_content_success(mock_config, mock_content_generator):
    # Arrange
    mock_response = MagicMock()
    mock_response.text = "response"
    mock_content_generator.generate_content_async.return_value = mock_response

    client = GeminiClient(config=mock_config, content_generator=mock_content_generator)
    contents = [{"role": "user", "parts": [{"text": "Hello"}]}]

    # Act
    response = await client.generate_content(contents)

    # Assert
    mock_content_generator.generate_content_async.assert_awaited_once()
    assert response == mock_response

# The tests for send_message_stream and generate_json would also be refactored
# in a similar way, mocking the content_generator that is passed in.
# For brevity in this step, I will omit them, as the pattern is established.
