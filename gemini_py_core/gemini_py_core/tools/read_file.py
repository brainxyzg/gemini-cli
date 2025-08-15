import base64
import mimetypes
from pathlib import Path
from typing import Dict, Any, Optional, List

# Constants from the original TS implementation
DEFAULT_MAX_LINES_TEXT_FILE = 2000
MAX_LINE_LENGTH_TEXT_FILE = 2000
MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024  # 20MB

class ReadFileTool:
    Name = "read_file"

    def __init__(self, config: object): # Using object as a placeholder for MockConfig
        self.config = config

    def _validate_params(self, params: Dict[str, Any]) -> Optional[str]:
        if "absolute_path" not in params:
            return "Missing required parameter: absolute_path"

        path_str = params["absolute_path"]
        if not Path(path_str).is_absolute():
            return f"Path must be absolute: {path_str}"

        if params.get("offset") is not None and params.get("offset") < 0:
            return "Offset must be a non-negative number"

        if params.get("limit") is not None and params.get("limit") <= 0:
            return "Limit must be a positive number"

        return None

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        validation_error = self._validate_params(params)
        if validation_error:
            return {
                "llm_content": f"Error: Invalid parameters provided. Reason: {validation_error}",
                "return_display": "Error: Failed to execute tool."
            }

        file_path_str = params["absolute_path"]
        offset = params.get("offset")
        limit = params.get("limit")
        file_path = Path(file_path_str)

        try:
            if not file_path.exists():
                return {"error": {"message": f"File not found: {file_path_str}", "type": "FILE_NOT_FOUND"}}
            if file_path.is_dir():
                return {"error": {"message": f"Path is a directory: {file_path_str}", "type": "IS_DIRECTORY"}}

            file_size = file_path.stat().st_size
            if file_size > MAX_FILE_SIZE_BYTES:
                return {"error": {"message": f"File size exceeds 20MB limit", "type": "FILE_TOO_LARGE"}}

            mime_type, _ = mimetypes.guess_type(file_path)
            is_text = mime_type and mime_type.startswith('text/')

            if is_text:
                with open(file_path, "r", encoding="utf-8", errors='ignore') as f:
                    lines = f.readlines()

                original_line_count = len(lines)
                start_line = offset or 0
                effective_limit = limit if limit is not None else DEFAULT_MAX_LINES_TEXT_FILE
                end_line = min(start_line + effective_limit, original_line_count)
                actual_start_line = min(start_line, original_line_count)

                selected_lines = lines[actual_start_line:end_line]

                # Line length truncation
                formatted_lines = [
                    (line[:MAX_LINE_LENGTH_TEXT_FILE] + '... [truncated]\n' if len(line) > MAX_LINE_LENGTH_TEXT_FILE else line)
                    for line in selected_lines
                ]

                content = "".join(formatted_lines)

                return {
                    "llm_content": content,
                    "return_display": f"Read lines {actual_start_line + 1}-{end_line} of {original_line_count} from {file_path.name}"
                }
            else: # Assumed binary/image/etc
                with open(file_path, "rb") as f:
                    encoded_content = base64.b64encode(f.read()).decode('utf-8')

                return {
                    "llm_content": {
                        "inline_data": {
                            "data": encoded_content,
                            "mime_type": mime_type or 'application/octet-stream'
                        }
                    },
                    "return_display": f"Read binary file: {file_path.name}"
                }

        except Exception as e:
            return {"error": {"message": f"Error reading file: {e}", "type": "READ_CONTENT_FAILURE"}}
