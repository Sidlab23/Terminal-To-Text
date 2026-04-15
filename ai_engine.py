import json
import re

import ollama

from models import CommandRequest, CommandResponse

SYSTEM_PROMPT = """\
You are a terminal command expert. Convert a natural-language task description into
the correct terminal command for the given platform and shell.

Platform-specific rules — follow these strictly:

Windows CMD:
  - NEVER use wmic (deprecated and removed in Windows 11).
  - Use: systeminfo, tasklist, netstat, ipconfig, dir, fc, find, attrib, etc.
  - For system specs, hardware info, or anything wmic would do, generate a
    PowerShell one-liner instead: powershell -Command "Get-CimInstance ..."
  - Prefer built-in CMD commands that work on all modern Windows versions.

Windows PowerShell:
  - Use Get-CimInstance instead of Get-WmiObject (deprecated).
  - Use modern cmdlets: Get-Process, Get-Service, Get-Item, Get-ChildItem, etc.

Linux / macOS (bash, zsh, fish):
  - Use standard POSIX tools available by default.
  - Prefer portable syntax that works across distros.

Respond ONLY with a single valid JSON object — no markdown, no explanation text, just JSON.

Required format:
{
  "command": "the exact command string",
  "explanation": "plain-English description of what every part does",
  "danger_level": "safe",
  "danger_reason": null,
  "shell_type": "bash"
}

danger_level rules:
  "safe"      — read-only, zero side effects
  "caution"   — modifies files or state, but reversible
  "dangerous" — deletes data, needs sudo/admin, or is irreversible

Set danger_reason to a short risk description whenever danger_level is not "safe".
shell_type must exactly match the requested shell (bash, zsh, fish, cmd, powershell)."""

_PLATFORM_NAMES = {"windows": "Windows", "macos": "macOS", "linux": "Linux"}


def generate_command(request: CommandRequest, model: str = "llama3.2") -> CommandResponse:
    user_msg = (
        f"Platform: {_PLATFORM_NAMES.get(request.platform.value, request.platform.value)}\n"
        f"Shell: {request.shell_type.value}\n"
        f"Task: {request.user_input}"
    )

    response = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        format="json",
        options={"temperature": 0.1},
    )

    raw: str = response["message"]["content"]

    # Parse JSON from response
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            data = json.loads(match.group())
        else:
            raise ValueError(f"No JSON found in AI response:\n{raw!r}")

    # Normalise danger_level so Pydantic won't reject an unexpected value
    if data.get("danger_level") not in ("safe", "caution", "dangerous"):
        data["danger_level"] = "caution"
        if not data.get("danger_reason"):
            data["danger_reason"] = (
                "Risk level unclear — review the command carefully before running."
            )

    return CommandResponse(**data)
