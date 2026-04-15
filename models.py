from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Platform(str, Enum):
    windows = "windows"
    macos = "macos"
    linux = "linux"


class ShellType(str, Enum):
    cmd = "cmd"
    powershell = "powershell"
    bash = "bash"
    zsh = "zsh"
    fish = "fish"


class DangerLevel(str, Enum):
    safe = "safe"
    caution = "caution"
    dangerous = "dangerous"


class CommandRequest(BaseModel):
    user_input: str = Field(..., description="Natural language task description")
    platform: Platform = Field(..., description="Target operating system")
    shell_type: ShellType = Field(..., description="Target shell")


class CommandResponse(BaseModel):
    command: str = Field(..., description="The exact terminal command to run")
    explanation: str = Field(..., description="Plain-English explanation of what it does")
    danger_level: DangerLevel = Field(
        DangerLevel.caution, description="Safety classification"
    )
    danger_reason: Optional[str] = Field(
        None, description="Risk explanation (required when not safe)"
    )
    shell_type: str = Field(..., description="Shell this command targets")


class ExecutionResult(BaseModel):
    command: str
    stdout: str
    stderr: str
    return_code: int
    success: bool
