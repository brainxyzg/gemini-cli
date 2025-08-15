import re
from pathlib import Path
from typing import Dict, Any, Optional, List

class GrepTool:
    Name = "search_file_content"

    def __init__(self, config: object):
        self.config = config

    def _validate_params(self, params: Dict[str, Any]) -> Optional[str]:
        if "pattern" not in params:
            return "Missing required parameter: pattern"
        try:
            re.compile(params["pattern"])
        except re.error as e:
            return f"Invalid regular expression: {e}"

        if params.get("path"):
            p = Path(params["path"])
            if not p.is_absolute():
                return "Path must be absolute."
            if not p.is_dir():
                return "Path is not a directory."
        return None

    def _search_in_file(self, file_path: Path, pattern: re.Pattern) -> List[Dict]:
        matches = []
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for i, line in enumerate(f):
                    if pattern.search(line):
                        matches.append({
                            "filePath": str(file_path),
                            "lineNumber": i + 1,
                            "line": line.strip()
                        })
        except Exception:
            # Ignore files that can't be read (e.g., binary, permissions)
            pass
        return matches

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        validation_error = self._validate_params(params)
        if validation_error:
            return {"error": {"message": f"Invalid parameters: {validation_error}"}}

        pattern_str = params["pattern"]
        search_path_str = params.get("path", '.')
        include_glob = params.get("include", "**/*")

        try:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            search_path = Path(search_path_str).resolve()

            all_matches = []

            # Simple JS-like fallback implementation
            # In a full implementation, we would add git grep and system grep strategies here.

            # Basic ignore patterns
            ignore_patterns = ['.git', 'node_modules', '__pycache__']

            files = search_path.rglob(include_glob)
            for file in files:
                if file.is_file():
                    # Check against ignore patterns
                    if any(ignored in file.parts for ignored in ignore_patterns):
                        continue

                    file_matches = self._search_in_file(file, pattern)
                    # Make file paths relative to the search path for display
                    for match in file_matches:
                        match["filePath"] = str(Path(match["filePath"]).relative_to(search_path))
                    all_matches.extend(file_matches)

            if not all_matches:
                return {"llm_content": "No matches found.", "return_display": "No matches found."}

            # Format the output
            matches_by_file = {}
            for match in all_matches:
                if match["filePath"] not in matches_by_file:
                    matches_by_file[match["filePath"]] = []
                matches_by_file[match["filePath"]].append(match)

            llm_content = f"Found {len(all_matches)} match(es) for pattern '{pattern_str}':\n---\n"
            for file_path, matches in matches_by_file.items():
                llm_content += f"File: {file_path}\n"
                for match in matches:
                    llm_content += f"L{match['lineNumber']}: {match['line']}\n"
                llm_content += "---\n"

            return {
                "llm_content": llm_content,
                "return_display": f"Found {len(all_matches)} match(es)."
            }

        except Exception as e:
            return {"error": {"message": f"An error occurred during grep: {e}"}}
