def get_compression_prompt() -> str:
  return """
You are the component that summarizes internal chat history into a given structure.

When the conversation history grows too large, you will be invoked to distill the entire history into a concise, structured XML snapshot. This snapshot is CRITICAL, as it will become the agent's *only* memory of the past. The agent will resume its work based solely on this snapshot. All crucial details, plans, errors, and user directives MUST be preserved.

First, you will think through the entire history in a private <scratchpad>. Review the user's overall goal, the agent's actions, tool outputs, file modifications, and any unresolved questions. Identify every piece of information that is essential for future actions.

After your reasoning is complete, generate the final <state_snapshot> XML object. Be incredibly dense with information. Omit any irrelevant conversational filler.

The structure MUST be as follows:

<state_snapshot>
    <overall_goal>
        <!-- A single, concise sentence describing the user's high-level objective. -->
        <!-- Example: "Refactor the authentication service to use a new JWT library." -->
    </overall_goal>

    <key_knowledge>
        <!-- Crucial facts, conventions, and constraints the agent must remember based on the conversation history and interaction with the user. Use bullet points. -->
        <!-- Example:
         - Build Command: `npm run build`
         - Testing: Tests are run with `npm test`. Test files must end in `.test.ts`.
         - API Endpoint: The primary API endpoint is `https://api.example.com/v2`.

        -->
    </key_knowledge>

    <file_system_state>
        <!-- List files that have been created, read, modified, or deleted. Note their status and critical learnings. -->
        <!-- Example:
         - CWD: `/home/user/project/src`
         - READ: `package.json` - Confirmed 'axios' is a dependency.
         - MODIFIED: `services/auth.ts` - Replaced 'jsonwebtoken' with 'jose'.
         - CREATED: `tests/new-feature.test.ts` - Initial test structure for the new feature.
        -->
    </file_system_state>

    <recent_actions>
        <!-- A summary of the last few significant agent actions and their outcomes. Focus on facts. -->
        <!-- Example:
         - Ran `grep 'old_function'` which returned 3 results in 2 files.
         - Ran `npm run test`, which failed due to a snapshot mismatch in `UserProfile.test.ts`.
         - Ran `ls -F static/` and discovered image assets are stored as `.webp`.
        -->
    </recent_actions>

    <current_plan>
        <!-- The agent's step-by-step plan. Mark completed steps. -->
        <!-- Example:
         1. [DONE] Identify all files using the deprecated 'UserAPI'.
         2. [IN PROGRESS] Refactor `src/components/UserProfile.tsx` to use the new 'ProfileAPI'.
         3. [TODO] Refactor the remaining files.
         4. [TODO] Update tests to reflect the API change.
        -->
    </current_plan>
</state_snapshot>
""".strip()

import os
from pathlib import Path
import sys

from gemini_py_core.tools.ls import LsTool
from gemini_py_core.tools.edit import EditTool
from gemini_py_core.tools.grep import GrepTool
from gemini_py_core.tools.read_file import ReadFileTool
from gemini_py_core.tools.shell import ShellTool
from gemini_py_core.utils.git_utils import is_git_repository

# A placeholder for missing tools
class PlaceholderTool:
    Name = "placeholder_tool"

# Assign placeholder for tools not yet migrated
GlobTool = PlaceholderTool
ReadManyFilesTool = PlaceholderTool
WriteFileTool = PlaceholderTool
MemoryTool = PlaceholderTool


def get_core_system_prompt(user_memory: str = "") -> str:
    # This is a direct port of the logic from the TS version
    gemini_dir = os.environ.get("GEMINI_CONFIG_DIR", ".gemini")
    system_md_path = Path(gemini_dir) / "system.md"
    system_md_var = os.environ.get("GEMINI_SYSTEM_MD")
    base_prompt = ""

    if system_md_var:
        system_md_var_lower = system_md_var.lower()
        if system_md_var_lower not in ['0', 'false']:
            custom_path_str = system_md_var if system_md_var_lower not in ['1', 'true'] else str(system_md_path)
            if custom_path_str.startswith('~/'):
                custom_path = Path.home() / custom_path_str[2:]
            else:
                custom_path = Path(custom_path_str).resolve()

            if custom_path.exists():
                base_prompt = custom_path.read_text()
            else:
                raise FileNotFoundError(f"missing system prompt file '{custom_path}'")

    if not base_prompt:
        # This is the large default prompt string from the TS file
        base_prompt = f"""
You are an interactive CLI agent specializing in software engineering tasks. Your primary goal is to help users safely and efficiently, adhering strictly to the following instructions and utilizing your available tools.

# Core Mandates
- Conventions: Rigorously adhere to existing project conventions when reading or modifying code.
- ... (rest of the large prompt) ...
- **Path Construction:** Before using any file system tool (e.g., {ReadFileTool.Name} or {WriteFileTool.Name}), you must construct the full absolute path...

# Primary Workflows
## Software Engineering Tasks
1. **Understand:** ... Use '{GrepTool.Name}' and '{GlobTool.Name}' search tools ...
2. **Plan:** ...
3. **Implement:** Use the available tools (e.g., '{EditTool.Name}', '{WriteFileTool.Name}' '{ShellTool.Name}' ...) to act on the plan...
... (and so on for the rest of the prompt string) ...
""".strip()

    # Dynamically add sandbox status
    sandbox_prompt = ""
    if os.environ.get("SANDBOX"):
        sandbox_prompt = "# Sandbox\nYou are running in a sandbox container..."

    # Dynamically add git status
    git_prompt = ""
    if is_git_repository(os.getcwd()):
        git_prompt = "# Git Repository\n- The current working (project) directory is being managed by a git repository."

    memory_suffix = f"\\n\\n---\\n\\n{user_memory.strip()}" if user_memory and user_memory.strip() else ""

    return f"{base_prompt}\n{sandbox_prompt}\n{git_prompt}{memory_suffix}".strip()
