import os
import hashlib
import shlex
from pathlib import Path

# Constants
GEMINI_DIR = ".gemini"
GOOGLE_ACCOUNTS_FILENAME = "google_accounts.json"
TMP_DIR_NAME = "tmp"
COMMANDS_DIR_NAME = "commands"

def tildeify_path(p: Path) -> str:
    """Replaces the home directory with a tilde."""
    home = Path.home()
    if p == home:
        return "~/"
    try:
        # Use os.path.join to avoid issues with how relative_to handles the root
        relative_path = p.relative_to(home)
        return os.path.join("~", str(relative_path))
    except ValueError:
        return str(p)

def make_relative(target_path: Path, root_directory: Path) -> str:
    """Calculates the relative path, returning '.' if they are the same."""
    try:
        relative = target_path.relative_to(root_directory)
        return str(relative) if str(relative) != '.' else '.'
    except ValueError:
        # Fallback for when paths are on different drives on Windows
        return str(target_path)

def escape_path(file_path: str) -> str:
    """
    Escapes special characters in a file path for shell compatibility.
    Uses shlex.quote for robustness.
    """
    return shlex.quote(file_path)

def get_project_hash(project_root: str) -> str:
    """Generates a unique hash for a project based on its root path."""
    return hashlib.sha256(project_root.encode('utf-8')).hexdigest()

def get_project_temp_dir(project_root: str) -> Path:
    """Generates a unique temporary directory path for a project."""
    project_hash = get_project_hash(project_root)
    return Path.home() / GEMINI_DIR / TMP_DIR_NAME / project_hash

def get_user_commands_dir() -> Path:
    """Returns the absolute path to the user-level commands directory."""
    return Path.home() / GEMINI_DIR / COMMANDS_DIR_NAME

def get_project_commands_dir(project_root: str) -> Path:
    """Returns the absolute path to the project-level commands directory."""
    return Path(project_root) / GEMINI_DIR / COMMANDS_DIR_NAME
