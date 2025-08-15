from typing import Dict, Any, Optional

class Config:
    """
    A configuration class for the Python core module.
    It holds configuration values and acts as a service locator.
    """
    def __init__(self, config_params: Dict[str, Any]):
        self._params = config_params
        self._tool_registry: Optional["ToolRegistry"] = None
        self._prompt_registry: Optional["PromptRegistry"] = None
        self._file_discovery_service: Optional["FileDiscoveryService"] = None
        # Add other service placeholders as needed
        self._gemini_client: Optional["GeminiClient"] = None

    async def initialize(self):
        """Initializes asynchronous components like the tool registry."""
        from gemini_py_core.core.client import GeminiClient
        from gemini_py_core.core.content_generator import create_content_generator
        from gemini_py_core.prompts.prompt_registry import PromptRegistry
        from gemini_py_core.services.file_discovery_service import FileDiscoveryService

        content_generator = create_content_generator(self)

        self._file_discovery_service = FileDiscoveryService(self.get_target_dir())
        self._tool_registry = await self.create_tool_registry()
        self._prompt_registry = PromptRegistry()
        # The client now receives the content generator instance
        self._gemini_client = GeminiClient(self, content_generator)
        # In a real scenario, the client would also be initialized.
        # await self._gemini_client.initialize(...)

    def get_model(self) -> str:
        return self._params.get("model", "gemini-1.5-flash")

    def get_embedding_model(self) -> str:
        return self._params.get("embedding_model", "models/embedding-001")

    def get_api_key(self) -> Optional[str]:
        return self._params.get("api_key")

    def get_target_dir(self) -> str:
        return self._params.get("target_dir", ".")

    def get_tool_registry(self) -> "ToolRegistry":
        if not self._tool_registry:
            raise RuntimeError("Tool registry not initialized. Call await config.initialize() first.")
        return self._tool_registry

    def get_prompt_registry(self) -> "PromptRegistry":
        if not self._prompt_registry:
            raise RuntimeError("Prompt registry not initialized. Call await config.initialize() first.")
        return self._prompt_registry

    def get_gemini_client(self) -> "GeminiClient":
        if not self._gemini_client:
            raise RuntimeError("Gemini client not initialized. Call await config.initialize() first.")
        return self._gemini_client

    # --- Placeholder methods for mocking in tests ---
    def get_workspace_context(self) -> Any:
        pass

    def get_file_service(self) -> "FileDiscoveryService":
        if not self._file_discovery_service:
            raise RuntimeError("File discovery service not initialized. Call await config.initialize() first.")
        return self._file_discovery_service

    async def create_tool_registry(self) -> "ToolRegistry":
        from gemini_py_core.tools.tool_registry import ToolRegistry
        from gemini_py_core.tools.ls import LsTool
        from gemini_py_core.tools.read_file import ReadFileTool
        from gemini_py_core.tools.grep import GrepTool
        from gemini_py_core.tools.edit import EditTool
        from gemini_py_core.tools.shell import ShellTool
        from gemini_py_core.tools.glob import GlobTool
        from gemini_py_core.tools.write_file import WriteFileTool

        registry = ToolRegistry(self)

        registry.register_tool(LsTool(self))
        registry.register_tool(ReadFileTool(self))
        registry.register_tool(GrepTool(self))
        registry.register_tool(EditTool(self))
        registry.register_tool(ShellTool(self))
        registry.register_tool(GlobTool(self))
        registry.register_tool(WriteFileTool(self))

        await registry.discover_all_tools()
        return registry
