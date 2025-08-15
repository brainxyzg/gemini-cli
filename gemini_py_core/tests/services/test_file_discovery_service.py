import pytest
from pathlib import Path

from gemini_py_core.services.file_discovery_service import FileDiscoveryService

@pytest.fixture
def project_with_ignores(tmp_path):
    proj_dir = tmp_path / "project"
    proj_dir.mkdir()

    # Create .gitignore
    (proj_dir / ".gitignore").write_text("*.log\nnode_modules/\ndist")

    # Create .geminiignore
    (proj_dir / ".geminiignore").write_text("secret.txt")

    # Create some files
    (proj_dir / "app.py").touch()
    (proj_dir / "app.log").touch()
    (proj_dir / "secret.txt").touch()

    node_dir = proj_dir / "node_modules"
    node_dir.mkdir()
    (node_dir / "some_lib").touch()

    dist_dir = proj_dir / "dist"
    dist_dir.mkdir()
    (dist_dir / "bundle.js").touch()

    return proj_dir

def test_file_discovery_service_should_ignore(project_with_ignores):
    # Arrange
    service = FileDiscoveryService(str(project_with_ignores))

    # Assert gitignore
    assert service.should_ignore_file("app.log") == True
    assert service.should_ignore_file("node_modules/some_lib") == True
    assert service.should_ignore_file(str(project_with_ignores / "dist/bundle.js")) == True

    # Assert geminiignore
    assert service.should_ignore_file("secret.txt") == True

    # Assert not ignored
    assert service.should_ignore_file("app.py") == False

def test_file_discovery_service_filter_files(project_with_ignores):
    # Arrange
    service = FileDiscoveryService(str(project_with_ignores))

    file_list = [
        "app.py",
        "app.log",
        "secret.txt",
        "node_modules/some_lib"
    ]

    # Act
    filtered = service.filter_files(file_list)

    # Assert
    assert filtered == ["app.py"]
