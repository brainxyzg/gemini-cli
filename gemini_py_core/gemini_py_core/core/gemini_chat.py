from typing import List, Dict, Any, AsyncGenerator
import google.generativeai as genai

# Forward declaration for type hint
class Config:
    pass

class GeminiChat:
    def __init__(self, config: "Config", generation_config: Dict, history: List[Dict]):
        self.config = config
        self.generation_config = generation_config
        self.history = history

        # Initialize the model from the SDK
        self.model = genai.GenerativeModel(
            model_name=config.get_model(),
            system_instruction=generation_config.get("system_instruction")
        )

        # Start a chat session with the initial history
        self.chat_session = self.model.start_chat(history=self.history)

    def get_history(self) -> List[Dict]:
        # The SDK's chat_session object stores the history
        return self.chat_session.history

    async def send_message_stream(
        self,
        contents: List[Dict[str, Any]],
        # generation_config from Turn will be merged here in a full impl
    ) -> AsyncGenerator[Any, None]:
        """
        Calls the Python SDK's send_message in streaming mode.
        """
        response_stream = await self.chat_session.send_message_async(
            content=contents,
            stream=True
        )
        return response_stream
