from typing import Protocol, Any, Dict, List, AsyncGenerator
import google.generativeai as genai

from .logging_content_generator import LoggingContentGenerator

# Using a Protocol to define the interface, which is Python's form of structural typing.
class ContentGenerator(Protocol):
    async def generate_content_async(self, *args, **kwargs) -> Any: ...
    async def embed_content_async(self, *args, **kwargs) -> Any: ...
    # ... other methods

def create_content_generator(config: "Config") -> ContentGenerator:
    """
    Factory function to create the appropriate content generator based on config.
    This is a simplified version for now, focusing on the standard API key path.
    """
    # In a full implementation, we would check config.authType and create
    # different generators (e.g., for Vertex, Code Assist, etc.)

    api_key = config.get_api_key()

    # The Python SDK handles auth implicitly if GOOGLE_API_KEY is set,
    # or you can configure it manually.
    if api_key:
        genai.configure(api_key=api_key)

    # The equivalent of `new GoogleGenAI().models` is just the `genai` module itself
    # for the standard use case. The SDK's top-level functions work on a
    # default, configured client.

    # We wrap the base generator in the logging decorator.
    # The `genai` module itself can be the wrapped object.
    return LoggingContentGenerator(genai, config)
