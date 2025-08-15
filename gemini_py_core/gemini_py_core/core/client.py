from typing import List, Any, Dict, AsyncGenerator
import json

from gemini_py_core.config.config import Config
from .content_generator import ContentGenerator

class GeminiClient:
    def __init__(self, config: Config, content_generator: ContentGenerator):
        self.config = config
        self.content_generator = content_generator
        self.embedding_model_name = self.config.get_embedding_model()
        self.chat_session = None

    async def generate_embedding(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        result = await self.content_generator.embed_content_async(
            model=self.embedding_model_name,
            content=texts,
            task_type="RETRIEVAL_DOCUMENT"
        )

        embeddings = result.get('embedding')
        if not embeddings or not isinstance(embeddings, list) or len(embeddings[0]) == 0:
             raise ValueError("API returned invalid or empty embeddings.")
        return embeddings

    async def generate_content(
        self,
        contents: List[Any],
        generation_config: Dict[str, Any] = None,
        model_name: str = None
    ) -> Any:
        model_to_use = model_name or self.config.get_model()
        # In a real implementation, we would pass the full request object
        # as defined in the ContentGenerator interface.
        response = await self.content_generator.generate_content_async(
            model=model_to_use,
            contents=contents,
            generation_config=generation_config
        )
        return response

    def start_chat(self, history: List[Dict[str, Any]] = None) -> "GeminiChat":
        from .gemini_chat import GeminiChat
        generation_config = {"system_instruction": "You are a helpful assistant."}

        self.chat_session = GeminiChat(
            config=self.config,
            generation_config=generation_config,
            history=history or []
        )
        return self.chat_session

    async def send_message_stream(
        self,
        contents: List[Any],
        prompt_id: str,
    ) -> AsyncGenerator[Any, None]:
        from .turn import Turn

        if not self.chat_session:
            self.start_chat()

        turn = Turn(self.chat_session, prompt_id)
        # The turn.run() itself returns the generator
        async for item in turn.run(contents):
            yield item

    async def generate_json(
        self,
        contents: List[Any],
        schema: Dict[str, Any],
        model_name: str = None,
    ) -> Dict[str, Any]:
        model_to_use = model_name or self.config.get_model()

        # This call is simplified. A full implementation would pass a
        # more structured request object.
        response = await self.content_generator.generate_content_async(
            model=model_to_use,
            contents=contents,
            generation_config={"response_mime_type": "application/json", "response_schema": schema}
        )

        try:
            # Assuming the response object has a .text attribute with the JSON string
            return json.loads(response.text)
        except (json.JSONDecodeError, AttributeError):
            raise ValueError("Failed to decode JSON response from model.")
