from pathlib import Path
from typing import Dict, Any, Optional

from gemini_py_core.utils.edit_corrector import ensure_correct_edit, ensure_correct_file_content

class WriteFileTool:
    Name = "write_file"

    def __init__(self, config: "Config"):
        self.config = config

    def _validate_params(self, params: Dict[str, Any]) -> Optional[str]:
        if "file_path" not in params:
            return "Missing required parameter: file_path"
        if "content" not in params:
            return "Missing required parameter: content"

        file_path = Path(params["file_path"])
        if not file_path.is_absolute():
            return "file_path must be absolute."

        if file_path.exists() and file_path.is_dir():
            return "Path is a directory, not a file."

        return None

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        validation_error = self._validate_params(params)
        if validation_error:
            return {"error": {"message": f"Invalid parameters: {validation_error}"}}

        file_path = Path(params["file_path"])
        proposed_content = params["content"]

        try:
            gemini_client = self.config.get_gemini_client()
            final_content = ""
            is_new_file = not file_path.exists()

            if is_new_file:
                final_content = await ensure_correct_file_content(
                    proposed_content, gemini_client
                )
            else:
                original_content = file_path.read_text(encoding="utf-8")
                # Use ensure_correct_edit to "fix" the new content relative to the old
                edit_params = {
                    "file_path": str(file_path),
                    "old_string": original_content,
                    "new_string": proposed_content
                }
                corrected = await ensure_correct_edit(
                    str(file_path), original_content, edit_params, gemini_client
                )
                final_content = corrected["params"]["new_string"]

            # Ensure parent directory exists and write the file
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(final_content, encoding="utf-8")

            message = f"Successfully created and wrote to new file: {file_path}" if is_new_file else f"Successfully overwrote file: {file_path}"
            return {"llm_content": message, "return_display": "File written successfully."}

        except Exception as e:
            return {"error": {"message": f"An error occurred during file write: {e}"}}
