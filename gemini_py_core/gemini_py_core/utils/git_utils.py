from pathlib import Path
import subprocess

def is_git_repository(path: str) -> bool:
    """Checks if a directory is a git repository."""
    try:
        # Use subprocess to run git rev-parse. This is more reliable than
        # just checking for a .git directory, as it respects .git files
        # that point to the actual directory (e.g., in submodules).
        subprocess.check_output(
            ['git', 'rev-parse', '--is-inside-work-tree'],
            cwd=path,
            stderr=subprocess.DEVNULL
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False
