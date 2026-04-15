@echo off
echo Building Terminal AI...
echo.

python -m PyInstaller ^
  --onefile ^
  --windowed ^
  --name TerminalAI ^
  --collect-all dearpygui ^
  --hidden-import pydantic ^
  --hidden-import pydantic.v1 ^
  --hidden-import ollama ^
  --hidden-import pyperclip ^
  --hidden-import httpx ^
  --hidden-import anyio ^
  --hidden-import anyio._backends._asyncio ^
  --hidden-import anyio._backends._trio ^
  main.py

echo.
if exist dist\TerminalAI.exe (
  echo Build successful: dist\TerminalAI.exe
) else (
  echo Build failed. Check output above.
)
pause
