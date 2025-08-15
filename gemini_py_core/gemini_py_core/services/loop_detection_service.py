import json
import hashlib
from typing import Dict, Any

TOOL_CALL_LOOP_THRESHOLD = 5

class LoopDetectionService:
    def __init__(self, config: "Config"):
        self.config = config
        self.prompt_id = ""
        self.last_tool_call_key: str | None = None
        self.tool_call_repetition_count: int = 0
        self.loop_detected = False

    def _get_tool_call_key(self, tool_call: Dict[str, Any]) -> str:
        args_string = json.dumps(tool_call.get("args", {}), sort_keys=True)
        key_string = f"{tool_call.get('name', '')}:{args_string}"
        return hashlib.sha256(key_string.encode('utf-8')).hexdigest()

    def _check_tool_call_loop(self, tool_call: Dict[str, Any]) -> bool:
        key = self._get_tool_call_key(tool_call)
        if self.last_tool_call_key == key:
            self.tool_call_repetition_count += 1
        else:
            self.last_tool_call_key = key
            self.tool_call_repetition_count = 1

        if self.tool_call_repetition_count >= TOOL_CALL_LOOP_THRESHOLD:
            # In a full implementation, we would log this event.
            return True
        return False

    def add_and_check(self, event: Dict[str, Any]) -> bool:
        if self.loop_detected:
            return True

        event_type = event.get("type")
        if event_type == "tool_call_request": # Assuming a simplified event type
            self.loop_detected = self._check_tool_call_loop(event.get("value", {}))

        # Placeholder for content loop check
        # elif event_type == "content":
        #     self.loop_detected = self._check_content_loop(event.get("value", ""))

        return self.loop_detected

    def reset(self, prompt_id: str):
        self.prompt_id = prompt_id
        self.last_tool_call_key = None
        self.tool_call_repetition_count = 0
        self.loop_detected = False
        # Reset other tracking states here
