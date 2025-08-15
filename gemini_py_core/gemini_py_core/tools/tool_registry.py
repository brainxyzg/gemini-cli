from typing import List, Dict, Any

class ToolRegistry:
    def __init__(self, config: "Config"):
        self.config = config
        self._tools: Dict[str, Any] = {}

    def register_tool(self, tool_instance: Any):
        # Using tool_instance.Name, assuming tools will have a Name class attribute
        self._tools[tool_instance.Name] = tool_instance

    def get_all_tools(self) -> List[Any]:
        return list(self._tools.values())

    def get_tool(self, name: str) -> Any:
        return self._tools.get(name)

    # In a full implementation, this would also handle discovering tools from commands, etc.
    async def discover_all_tools(self):
        pass # Placeholder for now
