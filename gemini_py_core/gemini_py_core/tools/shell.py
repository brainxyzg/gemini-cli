import asyncio
from pathlib import Path
from typing import Dict, Any, Optional

from gemini_py_core.services.shell_execution_service import ShellExecutionService

class ShellTool:
    Name = "run_shell_command"

    def __init__(self, config: object):
        self.config = config

    def _validate_params(self, params: Dict[str, Any]) -> Optional[str]:
        if "command" not in params or not params["command"].strip():
            return "Command cannot be empty."

        if params.get("directory"):
            # In a real implementation, we'd resolve this against a workspace root.
            # For now, this check is simplified.
            if not Path(params["directory"]).is_dir():
                return "Provided directory does not exist."
        return None

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        validation_error = self._validate_params(params)
        if validation_error:
            return {"error": {"message": f"Invalid parameters: {validation_error}"}}

        command = params["command"]
        directory = params.get("directory")

        # Abort signal for cancellation
        abort_signal = asyncio.Event()

        cumulative_stdout = []
        cumulative_stderr = []

        async def on_output(event: Dict):
            if event["stream"] == "stdout":
                cumulative_stdout.append(event["chunk"])
            else:
                cumulative_stderr.append(event["chunk"])

        try:
            result = await ShellExecutionService.execute(
                command,
                cwd=directory,
                on_output_event=on_output,
                abort_signal=abort_signal
            )

            stdout_str = "".join(cumulative_stdout).strip()
            stderr_str = "".join(cumulative_stderr).strip()

            llm_content = [
                f"Command: {command}",
                f"Directory: {directory or '(root)'}",
                f"Stdout: {stdout_str or '(empty)'}",
                f"Stderr: {stderr_str or '(empty)'}",
                f"Exit Code: {result['exitCode']}",
            ]

            return {
                "llm_content": "\n".join(llm_content),
                "return_display": stdout_str or stderr_str or f"Command finished with exit code {result['exitCode']}."
            }

        except FileNotFoundError:
             return {"error": {"message": "'bash' command not found. This tool requires a bash shell."}}
        except Exception as e:
            return {"error": {"message": f"An error occurred during shell execution: {e}"}}
