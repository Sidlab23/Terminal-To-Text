import platform as _platform
import subprocess

from models import ExecutionResult


def get_system_platform() -> str:
    system = _platform.system().lower()
    if system == "windows":
        return "windows"
    if system == "darwin":
        return "macos"
    return "linux"


def get_default_shell(platform: str) -> str:
    return {"windows": "powershell", "macos": "zsh", "linux": "bash"}.get(platform, "bash")


def run_command(command: str, shell_type: str, timeout: int = 30) -> ExecutionResult:
    if shell_type == "cmd":
        args = ["cmd", "/c", command]
    elif shell_type == "powershell":
        args = ["powershell", "-NoProfile", "-NonInteractive", "-Command", command]
    elif shell_type in ("bash", "zsh", "fish"):
        args = [shell_type, "-c", command]
    else:
        args = ["bash", "-c", command]

    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return ExecutionResult(
            command=command,
            stdout=proc.stdout,
            stderr=proc.stderr,
            return_code=proc.returncode,
            success=proc.returncode == 0,
        )
    except subprocess.TimeoutExpired:
        return ExecutionResult(
            command=command,
            stdout="",
            stderr=f"Command timed out after {timeout}s.",
            return_code=-1,
            success=False,
        )
    except FileNotFoundError:
        return ExecutionResult(
            command=command,
            stdout="",
            stderr=f"Shell not found: '{shell_type}'. Is it installed and on PATH?",
            return_code=-1,
            success=False,
        )
    except Exception as exc:
        return ExecutionResult(
            command=command,
            stdout="",
            stderr=str(exc),
            return_code=-1,
            success=False,
        )
