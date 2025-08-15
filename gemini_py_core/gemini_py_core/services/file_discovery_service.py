import pathspec
from pathlib import Path
from typing import List

from gemini_py_core.utils.git_utils import is_git_repository

GEMINI_IGNORE_FILE_NAME = ".geminiignore"

class FileDiscoveryService:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root).resolve()
        self.git_spec = self._load_spec_from_file(self.project_root / ".gitignore")
        self.gemini_spec = self._load_spec_from_file(self.project_root / GEMINI_IGNORE_FILE_NAME)

    def _load_spec_from_file(self, file_path: Path) -> pathspec.PathSpec:
        if file_path.is_file():
            lines = file_path.read_text().splitlines()
            return pathspec.PathSpec.from_lines('gitwildmatch', lines)
        return pathspec.PathSpec([])

    def should_ignore_file(self, file_path: str) -> bool:
        # pathspec works with relative paths from the root where .gitignore is
        p = Path(file_path)
        if not p.is_absolute():
            path_to_check = p
        else:
            try:
                path_to_check = p.relative_to(self.project_root)
            except ValueError:
                # File is outside the project root, don't ignore
                return False

        # Check gitignore
        if self.git_spec and self.git_spec.match_file(path_to_check):
            return True

        # Check geminiignore
        if self.gemini_spec and self.gemini_spec.match_file(path_to_check):
            return True

        return False

    def filter_files(self, file_paths: List[str]) -> List[str]:
        return [p for p in file_paths if not self.should_ignore_file(p)]
