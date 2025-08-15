import os
import fnmatch
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional, TypedDict

from gemini_py_core.config.config import Config

class FileEntry(TypedDict):
    name: str
    path: str
    is_directory: bool
    size: int
    modified_time: datetime

class ToolResult(TypedDict):
    llm_content: str
    return_display: str

class LsTool:
    Name = "list_directory"

    def __init__(self, config: Config):
        self.config = config

    def _validate_params(self, params: Dict[str, Any]) -> Optional[str]:
        if "path" not in params:
            return "Missing required parameter: path"

        path_str = params["path"]
        if not os.path.isabs(path_str):
            return f"Path must be absolute: {path_str}"

        # Placeholder for workspace check
        workspace = self.config.get_workspace_context()
        if not workspace["is_path_within_workspace"](path_str):
            return "Path must be within one of the workspace directories."

        return None

    def _should_ignore(self, filename: str, patterns: Optional[List[str]]) -> bool:
        if not patterns:
            return False
        for pattern in patterns:
            if fnmatch.fnmatch(filename, pattern):
                return True
        return False

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        validation_error = self._validate_params(params)
        if validation_error:
            return {
                "llm_content": f"Error: Invalid parameters provided. Reason: {validation_error}",
                "return_display": "Error: Failed to execute tool."
            }

        target_path_str = params["path"]
        ignore_patterns = params.get("ignore")

        try:
            target_path = Path(target_path_str)
            if not target_path.exists():
                 return {
                    "llm_content": f"Error: Directory not found or inaccessible: {target_path_str}",
                    "return_display": "Error: Directory not found or inaccessible."
                }
            if not target_path.is_dir():
                return {
                    "llm_content": f"Error: Path is not a directory: {target_path_str}",
                    "return_display": "Error: Path is not a directory."
                }

            files = list(target_path.iterdir())
            if not files:
                return {
                    "llm_content": f"Directory {target_path_str} is empty.",
                    "return_display": "Directory is empty."
                }

            entries: List[FileEntry] = []
            for item_path in files:
                if self._should_ignore(item_path.name, ignore_patterns):
                    continue

                file_service = self.config.get_file_service()
                if file_service.should_ignore_file(str(item_path)):
                    continue

                try:
                    stats = item_path.stat()
                    is_dir = item_path.is_dir()
                    entries.append({
                        "name": item_path.name,
                        "path": str(item_path),
                        "is_directory": is_dir,
                        "size": stats.st_size if not is_dir else 0,
                        "modified_time": datetime.fromtimestamp(stats.st_mtime)
                    })
                except OSError:
                    # Log error but don't fail the whole listing
                    print(f"Error accessing {item_path}")


            # Sort entries (directories first, then alphabetically)
            entries.sort(key=lambda e: (not e["is_directory"], e["name"]))

            directory_content = "\n".join([
                f"{'[DIR] ' if e['is_directory'] else ''}{e['name']}" for e in entries
            ])

            llm_content = f"Directory listing for {target_path_str}:\n{directory_content}"
            return_display = f"Listed {len(entries)} item(s)."

            return {"llm_content": llm_content, "return_display": return_display}

        except Exception as e:
            error_msg = f"Error listing directory: {e}"
            return {
                "llm_content": error_msg,
                "return_display": "Error: Failed to list directory."
            }
