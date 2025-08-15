import pytest
from pathlib import Path
import os

from gemini_py_core.services.git_service import GitService

@pytest.fixture
def mock_home_dir(tmp_path):
    """Creates a temporary home directory for testing."""
    home_dir = tmp_path / "home" / "user"
    home_dir.mkdir(parents=True)
    return home_dir

@pytest.fixture
def project_dir(tmp_path):
    """Creates a temporary project directory."""
    proj_dir = tmp_path / "project"
    proj_dir.mkdir()
    return proj_dir

@pytest.fixture
def git_service(project_dir, mock_home_dir, mocker):
    """Provides a GitService instance with a mocked home directory."""
    mocker.patch.object(Path, 'home', return_value=mock_home_dir)
    return GitService(str(project_dir))

def test_setup_shadow_repository(git_service, mock_home_dir):
    # Act
    git_service.setup_shadow_git_repository()

    # Assert
    history_dir = git_service._get_history_dir()
    assert history_dir.is_dir()

    shadow_git_dir = history_dir / ".git"
    assert shadow_git_dir.is_dir()

    # Check for initial commit
    repo = git_service._get_shadow_repo()
    assert repo.head.is_valid()
    assert len(list(repo.iter_commits('main'))) == 1

def test_create_and_restore_snapshot(git_service, project_dir):
    # --- Setup and Initial State ---
    git_service.setup_shadow_git_repository()

    file_a = project_dir / "a.txt"
    file_b = project_dir / "b.txt"

    file_a.write_text("version 1")

    # --- Create first snapshot ---
    snapshot1_hash = git_service.create_file_snapshot("first snapshot")
    assert isinstance(snapshot1_hash, str)
    assert len(snapshot1_hash) == 40

    # --- Modify the project ---
    file_a.write_text("version 2")
    file_b.write_text("this is a new file")

    assert file_a.read_text() == "version 2"
    assert file_b.exists()

    # --- Restore from the first snapshot ---
    git_service.restore_project_from_snapshot(snapshot1_hash)

    # --- Assert state is restored ---
    assert file_a.read_text() == "version 1"
    # git clean -fdx should have removed the new untracked file
    assert not file_b.exists()
