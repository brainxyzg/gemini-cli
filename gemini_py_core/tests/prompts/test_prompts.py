import pytest
import os
from pathlib import Path

from gemini_py_core.core import prompts

def test_get_core_system_prompt_default(mocker):
    # Arrange
    mocker.patch('gemini_py_core.core.prompts.is_git_repository', return_value=False)

    # Act
    prompt = prompts.get_core_system_prompt()

    # Assert
    assert "You are an interactive CLI agent" in prompt
    assert "# Sandbox" not in prompt # Default, no env var
    assert "# Git Repository" not in prompt # Default, mock will return false

def test_get_core_system_prompt_with_user_memory():
    # Act
    prompt = prompts.get_core_system_prompt(user_memory="Remember this fact.")

    # Assert
    assert "\\n\\n---\\n\\nRemember this fact." in prompt

def test_get_core_system_prompt_from_file(tmp_path, mocker):
    # Arrange
    p = tmp_path / "custom_system.md"
    p.write_text("Custom prompt from file.")
    mocker.patch.dict(os.environ, {"GEMINI_SYSTEM_MD": str(p)})
    mocker.patch('gemini_py_core.core.prompts.is_git_repository', return_value=False)

    # Act
    prompt = prompts.get_core_system_prompt()

    # Assert
    assert prompt.strip() == "Custom prompt from file."

def test_get_core_system_prompt_with_git_repo(mocker):
    # Arrange
    mocker.patch('gemini_py_core.core.prompts.is_git_repository', return_value=True)

    # Act
    prompt = prompts.get_core_system_prompt()

    # Assert
    assert "# Git Repository" in prompt
