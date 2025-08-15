import pytest
from pathlib import Path
from unittest.mock import AsyncMock

from gemini_py_core.tools.shell import ShellTool

class MockConfig:
    pass

@pytest.fixture
def shell_tool():
    return ShellTool(config=MockConfig())

@pytest.mark.asyncio
async def test_shell_simple_command(shell_tool, mocker):
    # Arrange
    mock_execute = mocker.patch(
        'gemini_py_core.services.shell_execution_service.ShellExecutionService.execute',
        new_callable=AsyncMock
    )
    # Simulate the service filling the output lists
    async def side_effect(command, cwd, on_output_event, abort_signal):
        await on_output_event({"stream": "stdout", "chunk": "hello world"})
        return {"exitCode": 0}
    mock_execute.side_effect = side_effect

    # Act
    result = await shell_tool.execute({"command": "echo 'hello world'"})

    # Assert
    assert "error" not in result
    assert "Stdout: hello world" in result["llm_content"]
    assert "Exit Code: 0" in result["llm_content"]

@pytest.mark.asyncio
async def test_shell_nonzero_exit_code(shell_tool, mocker):
    # Arrange
    mock_execute = mocker.patch(
        'gemini_py_core.services.shell_execution_service.ShellExecutionService.execute',
        new_callable=AsyncMock
    )
    async def side_effect(*args, **kwargs):
        return {"exitCode": 123}
    mock_execute.side_effect = side_effect

    # Act
    result = await shell_tool.execute({"command": "exit 123"})

    # Assert
    assert "error" not in result
    assert "Exit Code: 123" in result["llm_content"]

@pytest.mark.asyncio
async def test_shell_with_directory(tmp_path, shell_tool, mocker):
    # Arrange
    d = tmp_path / "subdir"
    d.mkdir()

    mock_execute = mocker.patch(
        'gemini_py_core.services.shell_execution_service.ShellExecutionService.execute',
        new_callable=AsyncMock
    )
    # Simulate the service's behavior
    async def side_effect(command, cwd, on_output_event, abort_signal):
        # In a real scenario, the service would run the command in `cwd`.
        # Here we just check if the cwd was passed correctly.
        assert cwd == str(d)
        return {"exitCode": 0}
    mock_execute.side_effect = side_effect

    # Act
    await shell_tool.execute({
        "command": "pwd",
        "directory": str(d)
    })

    # Assert
    mock_execute.assert_awaited_once()

@pytest.mark.asyncio
async def test_shell_empty_command(shell_tool):
    # Act
    result = await shell_tool.execute({"command": "   "}) # Whitespace only

    # Assert
    assert "error" in result
    assert "Command cannot be empty" in result["error"]["message"]

# --- Debugging Test for Async/Await ---
import asyncio

class Dummy:
    async def my_async_method(self, should_return_sync):
        if should_return_sync:
            return {"status": "sync_path"}
        await asyncio.sleep(0.01)
        return {"status": "async_path"}

@pytest.mark.asyncio
async def test_dummy_async_behavior():
    d = Dummy()
    # Test the path that doesn't await internally
    sync_result = await d.my_async_method(True)
    assert sync_result["status"] == "sync_path"

    # Test the path that does await internally
    async_result = await d.my_async_method(False)
    assert async_result["status"] == "async_path"
