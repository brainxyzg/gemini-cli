import os
from pathlib import Path
from typing import Dict, Any, Optional

from gemini_py_core.utils.edit_corrector import ensure_correct_edit

class EditTool:
    Name = "replace"

    def __init__(self, config: object):
        self.config = config

    def _validate_params(self, params: Dict[str, Any]) -> Optional[str]:
        required = ["file_path", "old_string", "new_string"]
        for r in required:
            if r not in params:
                return f"Missing required parameter: {r}"

        if not Path(params["file_path"]).is_absolute():
            return "file_path must be absolute."

        return None

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        validation_error = self._validate_params(params)
        if validation_error:
            return {"error": {"message": f"Invalid parameters: {validation_error}"}}

        file_path = Path(params["file_path"])
        original_old_string = params["old_string"]
        original_new_string = params["new_string"]
        expected_replacements = params.get("expected_replacements", 1)

        current_content: Optional[str] = None
        is_new_file = False

        try:
            if file_path.exists():
                if file_path.is_dir():
                    return {"error": {"message": "Path is a directory, not a file."}}
                current_content = file_path.read_text(encoding="utf-8")
            elif original_old_string == "":
                is_new_file = True
            else:
                return {"error": {"message": "File not found and old_string is not empty."}}

            if is_new_file:
                new_content = original_new_string
                occurrences = 1 # Conceptual
            else:
                # This now calls the AI-powered corrector function
                # Note: This requires a GeminiClient on the config object.
                # This will be handled during final integration.
                gemini_client = self.config.get_gemini_client()
                corrected = await ensure_correct_edit(
                    str(file_path), current_content, params, gemini_client
                )

                final_params = corrected["params"]
                occurrences = corrected["occurrences"]

                if occurrences == 0:
                    return {"error": {"message": "old_string not found in file, even after AI correction."}}

                if occurrences != expected_replacements:
                    return {"error": {"message": f"Expected {expected_replacements} replacements, but found {occurrences}."}}

                new_content = current_content.replace(
                    final_params["old_string"], final_params["new_string"], expected_replacements
                )

            # Ensure parent directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(new_content, encoding="utf-8")

            if is_new_file:
                return {"llm_content": f"Created new file: {file_path}", "return_display": "File created."}
            else:
                return {"llm_content": f"Successfully modified file: {file_path}", "return_display": "File modified."}

        except Exception as e:
            return {"error": {"message": f"An error occurred during edit: {e}"}}
