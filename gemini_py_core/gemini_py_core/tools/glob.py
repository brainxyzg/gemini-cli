import glob
from pathlib import Path
import time
from typing import Dict, Any, Optional, List

class GlobTool:
    Name = "glob"

    def __init__(self, config: object):
        self.config = config

    def _validate_params(self, params: Dict[str, Any]) -> Optional[str]:
        if "pattern" not in params or not params["pattern"].strip():
            return "The 'pattern' parameter cannot be empty."
        return None

    def _sort_file_entries(self, entries: List[Path]) -> List[Path]:
        """
        Sorts file entries based on recency and then alphabetically.
        A direct port of the logic from `glob.ts`.
        """
        now_timestamp_ms = time.time() * 1000
        one_day_in_ms = 24 * 60 * 60 * 1000

        def sort_key(p: Path):
            try:
                mtime_ms = p.stat().st_mtime_ns / 1_000_000
                is_recent = (now_timestamp_ms - mtime_ms) < one_day_in_ms
                # Sort key: (is_recent_flag, recency_value, alphabetical_path)
                # Recent files come first (is_recent=True -> 0)
                # Newest recent files come first (higher mtime -> lower -mtime)
                # Older files are sorted alphabetically
                return (not is_recent, -mtime_ms if is_recent else str(p))
            except FileNotFoundError:
                # File might have been deleted during sort, treat as old
                return (True, str(p))

        return sorted(entries, key=sort_key)

    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        validation_error = self._validate_params(params)
        if validation_error:
            return {"error": {"message": f"Invalid parameters: {validation_error}"}}

        pattern = params["pattern"]
        search_path_str = params.get("path", '.')

        search_path = Path(search_path_str).resolve()

        if not search_path.is_dir():
            return {"error": {"message": f"Search path is not a directory: {search_path}"}}

        # pathlib.glob doesn't have a straightforward case-insensitivity flag
        # that works like `nocase`. We'll use the `glob` module which is more flexible.
        # The pattern needs to be joined with the search path.
        full_pattern = str(search_path / pattern)

        # Note: `glob` doesn't support all features of the npm `glob` package out of the box,
        # especially `withFileTypes` and complex ignores. This is a simplified implementation.
        # We manually filter out directories.

        try:
            # We use recursive=True to support `**`
            all_paths = glob.glob(full_pattern, recursive=True)

            # Filter out directories and ignored paths
            ignore_patterns = ['/node_modules/', '/.git/']
            filtered_paths = [
                Path(p) for p in all_paths
                if not any(ignored in p for ignored in ignore_patterns) and Path(p).is_file()
            ]

            if not filtered_paths:
                return {"llm_content": f"No files found matching pattern '{pattern}'"}

            sorted_paths = self._sort_file_entries(filtered_paths)

            file_list_str = "\\n".join([str(p) for p in sorted_paths])

            return {
                "llm_content": f"Found {len(sorted_paths)} file(s) matching '{pattern}':\\n{file_list_str}",
                "return_display": f"Found {len(sorted_paths)} matching file(s)"
            }

        except Exception as e:
            return {"error": {"message": f"An error occurred during glob: {e}"}}
