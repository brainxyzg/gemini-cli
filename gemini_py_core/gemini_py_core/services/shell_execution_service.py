import asyncio
import os
import signal
from typing import Dict, Any, Callable, Coroutine

class ShellExecutionService:
    @staticmethod
    async def execute(
        command: str,
        cwd: str,
        on_output_event: Callable[[Dict], Coroutine],
        abort_signal: asyncio.Event,
    ) -> Dict[str, Any]:

        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
            start_new_session=True # Equivalent of detached: true
        )

        async def read_stream(stream, stream_name):
            while not stream.at_eof():
                line = await stream.readline()
                if not line:
                    break
                await on_output_event({
                    "type": "data",
                    "stream": stream_name,
                    "chunk": line.decode('utf-8', errors='ignore')
                })

        async def watch_abort():
            await abort_signal.wait()
            if proc.returncode is None: # If process is still running
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)

        # Create tasks for reading streams and watching for abort
        stdout_task = asyncio.create_task(read_stream(proc.stdout, 'stdout'))
        stderr_task = asyncio.create_task(read_stream(proc.stderr, 'stderr'))
        abort_task = asyncio.create_task(watch_abort())

        # Wait for all tasks to complete
        await asyncio.gather(stdout_task, stderr_task)

        # Wait for the process to terminate and get the exit code
        exit_code = await proc.wait()

        # Clean up the abort watcher
        abort_task.cancel()

        # The full result would be built from the streamed chunks
        # This is a simplified result structure for now.
        return {
            "exitCode": exit_code,
            "aborted": abort_signal.is_set(),
            "pid": proc.pid
        }
