import asyncio
import logging
import re
from typing import Dict, Tuple

logger = logging.getLogger(__name__)

# Regex to strip ANSI escape codes (colors, progress bars, etc)
ANSI_ESCAPE = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

class CLIAdapter:
    """
    Base class for wrapping external CLIs.
    """
    def _strip_ansi(self, text: str) -> str:
        return ANSI_ESCAPE.sub('', text)

    async def _run_command(self, cmd: str, *args, timeout: float = 60.0) -> Tuple[int, str, str]:
        """
        Runs an async subprocess with a timeout and returns (returncode, stdout, stderr).
        """
        logger.debug(f"Executing CLI: {cmd} {' '.join(args[:2])} (timeout={timeout}s)...")
        try:
            process = await asyncio.create_subprocess_exec(
                cmd,
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                return -1, "", f"Command '{cmd}' timed out after {timeout} seconds."

            # Use 'replace' to avoid UnicodeDecodeError on Windows/different locales
            out_str = self._strip_ansi(stdout.decode('utf-8', errors='replace')).strip()
            err_str = self._strip_ansi(stderr.decode('utf-8', errors='replace')).strip()
            
            return process.returncode, out_str, err_str
        except FileNotFoundError:
            return -1, "", f"Command '{cmd}' not found. Is the CLI installed?"
        except Exception as e:
            return -1, "", str(e)

class ClaudeAdapter(CLIAdapter):
    """Wraps the `claude` CLI."""
    async def generate(self, prompt: str) -> Dict[str, str]:
        # Claude headless mode: claude -p "$PROMPT"
        code, out, err = await self._run_command("claude", "-p", prompt)
        if code != 0:
            return {"status": "error", "output": err or out}
        return {"status": "ok", "output": out.strip()}

class GeminiAdapter(CLIAdapter):
    """Wraps the `gemini` CLI."""
    async def generate(self, prompt: str) -> Dict[str, str]:
        # Gemini headless mode: gemini -p "$PROMPT"
        code, out, err = await self._run_command("gemini", "-p", prompt)
        if code != 0:
            return {"status": "error", "output": err or out}
        return {"status": "ok", "output": out.strip()}

class CodexAdapter(CLIAdapter):
    """Wraps the `codex` CLI."""
    async def generate(self, prompt: str) -> Dict[str, str]:
        # Codex headless mode: codex exec "..."
        # Using --sandbox read-only enforces no-tools policy at the adapter level
        code, out, err = await self._run_command("codex", "exec", "--sandbox", "read-only", prompt)
        if code != 0:
            return {"status": "error", "output": err or out}
        return {"status": "ok", "output": out.strip()}

# Registry for easy routing
ADAPTERS = {
    "claude": ClaudeAdapter(),
    "gemini": GeminiAdapter(),
    "codex": CodexAdapter()
}