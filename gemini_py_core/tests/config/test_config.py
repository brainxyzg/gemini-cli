import pytest
from gemini_py_core.config.config import Config

def test_config_getters():
    # Arrange
    config_dict = {
        "model": "test-model",
        "embedding_model": "test-embedding-model",
        "api_key": "test-key",
        "target_dir": "/test/dir"
    }

    config = Config(config_params=config_dict)

    # Act & Assert
    assert config.get_model() == "test-model"
    assert config.get_embedding_model() == "test-embedding-model"
    assert config.get_api_key() == "test-key"
    assert config.get_target_dir() == "/test/dir"

def test_config_defaults():
    # Arrange
    config = Config(config_params={}) # Empty config

    # Act & Assert
    assert config.get_model() == "gemini-1.5-flash"
    assert config.get_embedding_model() == "models/embedding-001"
    assert config.get_api_key() is None
    assert config.get_target_dir() == "."

@pytest.mark.asyncio
async def test_config_initialization_and_tool_registry(mocker):
    # Arrange
    config = Config({})

    # Act
    await config.initialize()
    registry = config.get_tool_registry()

    # Assert
    assert registry is not None
    tools = registry.get_all_tools()
    tool_names = {tool.Name for tool in tools}

    # Check that all our migrated tools are registered
    expected_tools = {"list_directory", "read_file", "search_file_content", "replace", "run_shell_command", "glob", "write_file"}
    assert tool_names == expected_tools
