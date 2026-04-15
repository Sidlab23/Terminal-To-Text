# Terminal AI

A cross-platform desktop app that turns plain English into terminal commands — powered entirely by a local AI model running on your own machine. No internet required, no data sent anywhere.

---

## What it does

Type what you want to do, and Terminal AI generates the right command for your operating system and shell. It explains what the command does, warns you before running anything dangerous, and shows you the live output.

![Terminal AI screenshot](screenshot.png)

---

## Features

- **Natural language input** — describe what you want in plain English
- **Cross-platform** — Windows, macOS, Linux
- **Shell-aware** — generates the right syntax for PowerShell, CMD, Bash, Zsh, or Fish
- **Safety warnings** — commands are rated Safe / Caution / Dangerous with confirmation dialogs before anything risky runs
- **Clickable examples** — tap a prompt to get started instantly
- **Copy to clipboard** — one click to copy the command
- **Live output** — see stdout, stderr, and exit code right in the app
- **100% local** — uses Ollama, your AI runs on your own hardware

---

## Quick Start (Windows .exe)

### 1. Install Ollama

Download and install Ollama from **https://ollama.ai**

### 2. Pull a language model

Open a terminal and run:

```
ollama pull llama3.2
```

This downloads a ~2 GB model. Only needs to be done once.

### 3. Start Ollama

```
ollama serve
```

Or enable "Start Ollama on login" in the Ollama system tray settings.

### 4. Run TerminalAI.exe

Double-click `TerminalAI.exe`. That's it.

---

## Running from Source

**Requirements:** Python 3.8+, pip

```bash
# Clone or download the project
cd "Terminal To Text"

# Install dependencies
pip install -r requirements.txt

# Run
python main.py
```

---

## Supported Models

Select the model in the top-left dropdown. All models must be pulled first via `ollama pull <name>`.

| Model | Notes |
|---|---|
| `llama3.2` | Recommended — fast and accurate |
| `llama3` | Good general-purpose alternative |
| `mistral` | Very capable, slightly larger |
| `qwen2.5-coder` | Excellent for code/shell tasks |
| `codellama` | Strong for technical commands |
| `gemma3` | Google's efficient model |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Error: Connection refused` | Run `ollama serve` in a terminal |
| `Error: model not found` | Run `ollama pull llama3.2` |
| Command not found after running | Wrong shell selected — switch to PowerShell on Windows |
| App opens then closes immediately | Check that Ollama is running |
| Slow response | Normal — the AI is running locally. Larger models are slower. |

---

## Tech Stack

- **[Ollama](https://ollama.ai)** — local LLM inference
- **[Pydantic](https://docs.pydantic.dev)** — structured AI output validation
- **[Dear PyGui](https://github.com/hoffstadt/DearPyGui)** — GPU-accelerated desktop UI
- **Python 3.8+**

---

## Building the .exe yourself

```bash
pip install pyinstaller
build.bat
```

The executable is written to `dist/TerminalAI.exe`.

---

## Privacy

Everything runs locally. Your queries, commands, and output never leave your machine.
