import argparse
import json
import sys
from typing import Dict, Any

# Ensure the tools package is in the python path
# This might be needed depending on how the script is called.
# For `python -m gemini_py_core.main`, it's generally handled.
from .tools.ls import LsTool
from .tools.read_file import ReadFileTool
from .tools.grep import GrepTool
from .tools.edit import EditTool
from .tools.shell import ShellTool
from .config.config import Config

# A simple registry to map tool names to tool classes
TOOL_REGISTRY = {
    "ls": LsTool,
    "read_file": ReadFileTool,
    "grep": GrepTool,
    "edit": EditTool,
    "shell": ShellTool,
}

import asyncio
import inspect

async def main():
    """
    Dispatcher for Python tools.
    This script is called from the TypeScript side to execute Python tools.
    """
    parser = argparse.ArgumentParser(description="Gemini Python Tool Dispatcher")
    parser.add_argument(
        "tool_name",
        type=str,
        help="The name of the tool to execute."
    )
    parser.add_argument(
        "--params",
        type=str,
        required=True,
        help="A JSON string containing the parameters for the tool."
    )

    args = parser.parse_args()

    tool_name = args.tool_name
    try:
        params: Dict[str, Any] = json.loads(args.params)
    except json.JSONDecodeError:
        print(json.dumps({"error": "Invalid JSON in --params argument"}), file=sys.stderr)
        sys.exit(1)

    try:
        # Instantiate and initialize the config
        config = Config({})
        await config.initialize()

        tool_registry = config.get_tool_registry()
        tool_instance = tool_registry.get_tool(tool_name)

        if not tool_instance:
            print(json.dumps({"error": f"Tool '{tool_name}' not found in registry."}), file=sys.stderr)
            sys.exit(1)

        if inspect.iscoroutinefunction(tool_instance.execute):
            result = await tool_instance.execute(params)
        else:
            result = tool_instance.execute(params)

        # Print the result as a JSON string to stdout
        print(json.dumps(result))

    except Exception as e:
        print(json.dumps({"error": f"An unexpected error occurred: {e}"}), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
