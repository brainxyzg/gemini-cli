from typing import List, Dict, Any, Optional

# A placeholder for the DiscoveredMCPPrompt type
class DiscoveredMCPPrompt(Dict):
    pass

class PromptRegistry:
    def __init__(self):
        self._prompts: Dict[str, DiscoveredMCPPrompt] = {}

    def register_prompt(self, prompt: DiscoveredMCPPrompt):
        name = prompt.get("name")
        if not name:
            return

        if name in self._prompts:
            server_name = prompt.get("serverName", "unknown")
            new_name = f"{server_name}_{name}"
            print(f"Warning: Prompt with name '{name}' is already registered. Renaming to '{new_name}'.")
            prompt["name"] = new_name
            self._prompts[new_name] = prompt
        else:
            self._prompts[name] = prompt

    def get_all_prompts(self) -> List[DiscoveredMCPPrompt]:
        return sorted(list(self._prompts.values()), key=lambda p: p.get("name", ""))

    def get_prompt(self, name: str) -> Optional[DiscoveredMCPPrompt]:
        return self._prompts.get(name)

    def clear(self):
        self._prompts.clear()
