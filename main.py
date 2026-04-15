"""
Terminal AI — natural language to terminal command
Powered by Ollama + Pydantic + Dear PyGui
"""

import subprocess
import sys
import threading

import dearpygui.dearpygui as dpg

from ai_engine import generate_command
from executor import get_default_shell, get_system_platform, run_command
from models import CommandRequest

# ── App state ─────────────────────────────────────────────────────────────────
_response = None        # last CommandResponse from AI
_generating = False
_running = False

_auto_platform = get_system_platform()
_auto_shell = get_default_shell(_auto_platform)

SHELL_MAP = {
    "linux":   ["bash", "zsh", "fish"],
    "macos":   ["zsh", "bash"],
    "windows": ["powershell", "cmd"],
}

MODELS = [
    "llama3.2",
    "llama3",
    "mistral",
    "qwen2.5-coder",
    "codellama",
    "gemma3",
]

# ── Colour palette ────────────────────────────────────────────────────────────
# Near-black base with cold dark panels
BG          = (3,   5,   9,  255)          # viewport background — almost black
PANEL       = (7,  11,  18, 252)           # child window fill
PANEL2      = (10, 15,  25, 255)           # popup / modal fill
INPUT_BG    = (10, 15,  24, 255)           # text-field fill
BORDER      = (28, 42,  65, 140)           # subtle borders
ACCENT      = (72, 148, 238, 255)          # sky-blue highlight
TEXT        = (175, 192, 218, 255)         # primary text
MUTED       = (85, 108, 142, 255)          # secondary / hint text
MONO_C      = (95,  195, 110, 255)         # terminal-green for commands
SAFE_C      = (48,  172,  65, 255)
CAUTION_C   = (200, 144,  28, 255)
DANGER_C    = (238,  68,  60, 255)
BTN_GREEN   = (35,  148,  75, 210)
BTN_GREEN_H = (48,  178,  95, 255)
BTN_GREEN_A = (26,  118,  58, 255)
BTN_RED     = (178,  45,  43, 210)
BTN_RED_H   = (208,  60,  57, 255)
BTN_RED_A   = (145,  33,  32, 255)
FOOTER      = (28,  42,   68, 255)


def _danger_info(level: str):
    return {
        "safe":      (SAFE_C,    " Safe"),
        "caution":   (CAUTION_C, " Caution"),
        "dangerous": (DANGER_C,  " DANGEROUS"),
    }.get(level, (MUTED, f" {level}"))


# ── Themes ────────────────────────────────────────────────────────────────────
def _build_global_theme():
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvAll):
            # Backgrounds
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg,             BG)
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg,              PANEL)
            dpg.add_theme_color(dpg.mvThemeCol_PopupBg,              PANEL2)
            # Borders
            dpg.add_theme_color(dpg.mvThemeCol_Border,               BORDER)
            dpg.add_theme_color(dpg.mvThemeCol_BorderShadow,         (0, 0, 0, 0))
            # Text
            dpg.add_theme_color(dpg.mvThemeCol_Text,                 TEXT)
            dpg.add_theme_color(dpg.mvThemeCol_TextDisabled,         MUTED)
            # Buttons
            dpg.add_theme_color(dpg.mvThemeCol_Button,               (48, 105, 188, 200))
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered,        (62, 130, 215, 240))
            dpg.add_theme_color(dpg.mvThemeCol_ButtonActive,         (36,  84, 158, 255))
            # Input / frame
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg,              INPUT_BG)
            dpg.add_theme_color(dpg.mvThemeCol_FrameBgHovered,       (18, 28,  46, 255))
            dpg.add_theme_color(dpg.mvThemeCol_FrameBgActive,        (24, 36,  58, 255))
            # Scrollbar
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarBg,          (4,   7,  13, 200))
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrab,        (35,  54,  88, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabHovered, (50,  75, 118, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabActive,  (68,  98, 152, 255))
            # Title bar
            dpg.add_theme_color(dpg.mvThemeCol_TitleBg,              BG)
            dpg.add_theme_color(dpg.mvThemeCol_TitleBgActive,        (5,   9,  16, 255))
            dpg.add_theme_color(dpg.mvThemeCol_TitleBgCollapsed,     (3,   5,  10, 200))
            # Separator / header
            dpg.add_theme_color(dpg.mvThemeCol_Separator,            BORDER)
            dpg.add_theme_color(dpg.mvThemeCol_SeparatorHovered,     ACCENT)
            dpg.add_theme_color(dpg.mvThemeCol_Header,               (48, 105, 188,  95))
            dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered,        (48, 105, 188, 155))
            dpg.add_theme_color(dpg.mvThemeCol_HeaderActive,         (48, 105, 188, 230))
            # Misc
            dpg.add_theme_color(dpg.mvThemeCol_CheckMark,            ACCENT)
            dpg.add_theme_color(dpg.mvThemeCol_SliderGrab,           ACCENT)
            dpg.add_theme_color(dpg.mvThemeCol_SliderGrabActive,     ACCENT)

            # Rounding — the "glassy" feel
            dpg.add_theme_style(dpg.mvStyleVar_WindowRounding,    14)
            dpg.add_theme_style(dpg.mvStyleVar_ChildRounding,     10)
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding,      8)
            dpg.add_theme_style(dpg.mvStyleVar_GrabRounding,       6)
            dpg.add_theme_style(dpg.mvStyleVar_PopupRounding,     10)
            dpg.add_theme_style(dpg.mvStyleVar_ScrollbarRounding,  8)
            dpg.add_theme_style(dpg.mvStyleVar_TabRounding,        8)

            # Spacing
            dpg.add_theme_style(dpg.mvStyleVar_WindowPadding,    20, 16)
            dpg.add_theme_style(dpg.mvStyleVar_FramePadding,     12,  8)
            dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing,       8,  8)
            dpg.add_theme_style(dpg.mvStyleVar_ItemInnerSpacing,  6,  5)
            dpg.add_theme_style(dpg.mvStyleVar_IndentSpacing,    16)
            dpg.add_theme_style(dpg.mvStyleVar_ScrollbarSize,     8)
            dpg.add_theme_style(dpg.mvStyleVar_GrabMinSize,       6)

            # Borders
            dpg.add_theme_style(dpg.mvStyleVar_WindowBorderSize,  1)
            dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize,   1)
            dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize,   0)

    dpg.bind_theme(t)


def _btn_theme(base, hover, active):
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvButton):
            dpg.add_theme_color(dpg.mvThemeCol_Button,        base)
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, hover)
            dpg.add_theme_color(dpg.mvThemeCol_ButtonActive,  active)
    return t


def _terminal_input_theme():
    """Near-black terminal look for the command / output text areas."""
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvInputText):
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg,       (4, 7, 13, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Text,          MONO_C)
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 6)
            dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1)
    return t


# ── Callbacks ─────────────────────────────────────────────────────────────────
def _on_platform(sender, value, _):
    global _auto_platform, _auto_shell
    _auto_platform = value
    shells = SHELL_MAP.get(value, ["bash"])
    _auto_shell = shells[0]
    dpg.configure_item("shell_combo", items=shells, default_value=_auto_shell)


def _on_shell(sender, value, _):
    global _auto_shell
    _auto_shell = value


def _set_status(msg: str, color=None):
    dpg.set_value("status_txt", msg)
    if color:
        dpg.configure_item("status_txt", color=color)


def _on_example(sender, _, user_data):
    """Fill input with the clicked example and focus it."""
    dpg.set_value("input_text", user_data)
    dpg.focus_item("input_text")


def _on_generate(sender, _, __):
    global _generating, _response
    if _generating:
        return

    text = dpg.get_value("input_text").strip()
    if not text:
        _set_status("Please describe what you want to do.", CAUTION_C)
        return

    _generating = True
    dpg.configure_item("generate_btn", enabled=False, label=" Generating...")
    dpg.configure_item("enter_hint", show=False)
    dpg.configure_item("tip_panel",  show=False)
    _set_status("Asking AI, please wait...", MUTED)
    dpg.configure_item("cmd_panel", show=False)
    dpg.configure_item("out_panel", show=False)

    model    = dpg.get_value("model_combo")
    platform = _auto_platform
    shell    = _auto_shell

    def _worker():
        global _generating, _response
        try:
            req  = CommandRequest(user_input=text, platform=platform, shell_type=shell)
            resp = generate_command(req, model=model)
            _response = resp

            color, label = _danger_info(resp.danger_level.value)
            dpg.set_value("cmd_text",     resp.command)
            dpg.set_value("explanation",  resp.explanation)
            dpg.set_value("shell_badge",  f"[{resp.shell_type.upper()}]")
            dpg.set_value("danger_badge", label)
            dpg.configure_item("danger_badge", color=color)

            if resp.danger_level.value in ("caution", "dangerous") and resp.danger_reason:
                dpg.set_value("warn_text", f"  Warning: {resp.danger_reason}")
                dpg.configure_item(
                    "warn_text", show=True,
                    color=CAUTION_C if resp.danger_level.value == "caution" else DANGER_C,
                )
            else:
                dpg.configure_item("warn_text", show=False)

            dpg.configure_item("cmd_panel", show=True)
            _resize_panels()
            _set_status("Command ready.", SAFE_C)

        except Exception as exc:
            _set_status(f"Error: {exc}", DANGER_C)
        finally:
            _generating = False
            dpg.configure_item("generate_btn", enabled=True, label=" Generate Command")
            dpg.configure_item("enter_hint", show=False)

    threading.Thread(target=_worker, daemon=True).start()


def _on_copy(sender, _, __):
    cmd = dpg.get_value("cmd_text")
    copied = False

    # Try pyperclip first
    try:
        import pyperclip
        pyperclip.copy(cmd)
        copied = True
    except Exception:
        pass

    # Platform fallbacks
    if not copied:
        try:
            if sys.platform == "win32":
                subprocess.run("clip", input=cmd.encode(), check=True, shell=True)
                copied = True
            elif sys.platform == "darwin":
                subprocess.run(["pbcopy"], input=cmd.encode(), check=True)
                copied = True
        except Exception:
            pass

    if copied:
        _set_status("Copied to clipboard!", SAFE_C)
    else:
        _set_status("Install pyperclip for clipboard support.", CAUTION_C)


def _do_run():
    global _running
    _running = True
    cmd   = dpg.get_value("cmd_text")
    shell = _auto_shell

    dpg.configure_item("run_btn",  enabled=False, label=" Running...")
    dpg.configure_item("out_panel", show=True)
    _resize_panels()
    dpg.set_value("out_text", f"$ {cmd}\n\nRunning...")

    def _worker():
        global _running
        result = run_command(cmd, shell)

        parts = [f"$ {cmd}\n\n"]
        if result.stdout:
            parts.append(result.stdout)
        if result.stderr:
            if result.stdout:
                parts.append("\n--- stderr ---\n")
            parts.append(result.stderr)
        if not result.stdout and not result.stderr:
            parts.append("(no output)")
        parts.append(f"\n\n[exit {result.return_code}]")

        dpg.set_value("out_text", "".join(parts))
        dpg.configure_item("run_btn", enabled=True, label=" Run")

        if result.success:
            _set_status("Completed successfully.", SAFE_C)
        else:
            _set_status(f"Exited with code {result.return_code}.", CAUTION_C)

        _running = False

    threading.Thread(target=_worker, daemon=True).start()


def _on_run(sender, _, __):
    global _response
    if not _response:
        return
    level = _response.danger_level.value
    if level == "dangerous":
        dpg.configure_item("danger_modal", show=True)
    elif level == "caution":
        dpg.configure_item("caution_modal", show=True)
    else:
        _do_run()


def _on_confirm_run(sender, _, __):
    dpg.configure_item("danger_modal",  show=False)
    dpg.configure_item("caution_modal", show=False)
    _do_run()


def _on_cancel(sender, _, __):
    dpg.configure_item("danger_modal",  show=False)
    dpg.configure_item("caution_modal", show=False)


# ── UI layout ─────────────────────────────────────────────────────────────────
# Fixed pixel cost of everything except the three variable-height panels:
#   title row + sep + spacers + config row + footer + win padding + inter-panel spacers ≈ 221px
_OVERHEAD = 221
_IN_H     = 168   # input panel — fixed, content never changes


def _resize_panels():
    """Fit all visible panels into the viewport with no external scroll."""
    vh        = dpg.get_viewport_height()
    remaining = max(200, vh - _OVERHEAD - _IN_H)

    cmd_vis = dpg.is_item_shown("cmd_panel")
    out_vis = dpg.is_item_shown("out_panel")

    if not cmd_vis and not out_vis:
        # Initial state: tip panel fills the space below input
        if dpg.is_item_shown("tip_panel"):
            dpg.configure_item("tip_panel", height=max(80, remaining))
    elif cmd_vis and not out_vis:
        # Command generated but not yet run
        dpg.configure_item("cmd_panel", height=max(220, remaining))
    else:
        # All three panels visible
        cmd_h = max(220, int(remaining * 0.40))
        out_h = max(120, remaining - cmd_h)
        dpg.configure_item("cmd_panel", height=cmd_h)
        dpg.configure_item("out_panel", height=out_h)


def _build_ui(mono_font):
    term_t  = _terminal_input_theme()
    green_t = _btn_theme(BTN_GREEN, BTN_GREEN_H, BTN_GREEN_A)
    red_t   = _btn_theme(BTN_RED,   BTN_RED_H,   BTN_RED_A)

    # ── Main window (fills viewport via set_primary_window) ──────────────────
    with dpg.window(tag="root", no_title_bar=True, no_move=True,
                    no_resize=True, no_scrollbar=True):

        # Title row
        with dpg.group(horizontal=True):
            dpg.add_text("Terminal AI", color=ACCENT)
            dpg.add_spacer(width=10)
            dpg.add_text("-  natural language to terminal command", color=MUTED)
        dpg.add_separator()
        dpg.add_spacer(height=6)

        # Config row (model / platform / shell)
        with dpg.group(horizontal=True):
            dpg.add_text("Model:", color=MUTED)
            dpg.add_combo(MODELS, default_value=MODELS[0],
                          tag="model_combo", width=155)
            dpg.add_spacer(width=14)
            dpg.add_text("Platform:", color=MUTED)
            dpg.add_combo(list(SHELL_MAP.keys()), default_value=_auto_platform,
                          tag="platform_combo", width=110, callback=_on_platform)
            dpg.add_spacer(width=14)
            dpg.add_text("Shell:", color=MUTED)
            dpg.add_combo(SHELL_MAP[_auto_platform], default_value=_auto_shell,
                          tag="shell_combo", width=110, callback=_on_shell)

        dpg.add_spacer(height=14)

        # ── Input panel (fixed height — content never changes) ───────────────
        with dpg.child_window(height=_IN_H, border=True, no_scrollbar=True, tag="in_panel"):
            dpg.add_text("What do you want to do?", color=ACCENT)
            dpg.add_spacer(height=8)
            dpg.add_input_text(
                tag="input_text",
                width=-1,
                hint=(
                    "e.g.  list all files in this folder  |  "
                    "find files larger than 100 MB  |  "
                    "show running processes  |  kill a process by name"
                ),
                on_enter=True,
                callback=_on_generate,
            )
            dpg.add_spacer(height=8)
            with dpg.group(horizontal=True):
                dpg.add_button(
                    label=" Generate Command",
                    tag="generate_btn",
                    callback=_on_generate,
                    width=178,
                    height=32,
                )
                dpg.add_spacer(width=12)
                dpg.add_text("Press Enter or click Generate", color=MUTED, tag="enter_hint")
                dpg.add_spacer(width=8)
                dpg.add_text("", tag="status_txt", color=MUTED)

        dpg.add_spacer(height=10)

        # ── Tip panel (shown initially, hidden once first command is generated) ─
        with dpg.child_window(height=200, border=True, no_scrollbar=False, tag="tip_panel"):
            dpg.add_text("Try an example  (click to fill the input above)", color=MUTED)
            dpg.add_spacer(height=6)
            for _ex in [
                "list all files in the current folder",
                "find files larger than 100 MB",
                "show all running processes",
                "check available disk space",
                "create a folder named projects",
                "compress a folder into a zip file",
            ]:
                dpg.add_button(
                    label=f"   {_ex}",
                    callback=_on_example,
                    user_data=_ex,
                    width=-1,
                    height=28,
                )

        # ── Command panel (hidden until a command is generated) ───────────────
        with dpg.child_window(height=210, border=True, no_scrollbar=True, tag="cmd_panel", show=False):
            # Header row: label + shell badge + danger badge
            with dpg.group(horizontal=True):
                dpg.add_text("Generated Command", color=ACCENT)
                dpg.add_spacer(width=8)
                dpg.add_text("", tag="shell_badge",  color=(95, 200, 125, 255))
                dpg.add_spacer(width=8)
                dpg.add_text("", tag="danger_badge")

            dpg.add_spacer(height=6)

            # Command text (read-only, monospace, terminal green)
            cmd_item = dpg.add_input_text(
                tag="cmd_text",
                width=-1,
                height=38,
                readonly=True,
            )
            if mono_font:
                dpg.bind_item_font(cmd_item, mono_font)
            dpg.bind_item_theme(cmd_item, term_t)

            dpg.add_spacer(height=6)
            dpg.add_text("", tag="explanation", color=MUTED, wrap=0)
            dpg.add_text("", tag="warn_text",   show=False,  wrap=0)
            dpg.add_spacer(height=8)

            # Action buttons
            with dpg.group(horizontal=True):
                dpg.add_button(
                    label=" Copy",
                    tag="copy_btn",
                    callback=_on_copy,
                    width=88,
                    height=30,
                )
                dpg.add_spacer(width=8)
                run_b = dpg.add_button(
                    label=" Run",
                    tag="run_btn",
                    callback=_on_run,
                    width=88,
                    height=30,
                )
                dpg.bind_item_theme(run_b, green_t)

        dpg.add_spacer(height=10)

        # ── Output panel (hidden until command is run) ────────────────────────
        with dpg.child_window(height=140, border=True, no_scrollbar=True, tag="out_panel", show=False):
            dpg.add_text("Output", color=ACCENT)
            dpg.add_spacer(height=6)
            out_item = dpg.add_input_text(
                tag="out_text",
                multiline=True,
                readonly=True,
                width=-1,
                height=-1,
            )
            if mono_font:
                dpg.bind_item_font(out_item, mono_font)
            dpg.bind_item_theme(out_item, term_t)

        dpg.add_spacer(height=8)
        dpg.add_text(
            "Powered by Ollama  *  Pydantic  *  Dear PyGui   "
            "  requires: ollama serve",
            color=FOOTER,
        )

    # ── Dangerous command modal ───────────────────────────────────────────────
    with dpg.window(
        label="Dangerous Command",
        modal=True,
        show=False,
        tag="danger_modal",
        no_resize=True,
        width=450,
        pos=(225, 240),
    ):
        dpg.add_text("DANGEROUS COMMAND", color=DANGER_C)
        dpg.add_separator()
        dpg.add_spacer(height=8)
        dpg.add_text(
            "This command may permanently delete data, require elevated\n"
            "privileges (sudo/admin), or make irreversible system changes.\n\n"
            "Are you absolutely sure you want to run it?",
            color=TEXT,
            wrap=410,
        )
        dpg.add_spacer(height=12)
        with dpg.group(horizontal=True):
            yes_b = dpg.add_button(
                label=" Yes, run it anyway",
                callback=_on_confirm_run,
                width=160,
                height=34,
            )
            dpg.bind_item_theme(yes_b, red_t)
            dpg.add_spacer(width=10)
            dpg.add_button(label=" Cancel", callback=_on_cancel, width=100, height=34)

    # ── Caution modal ─────────────────────────────────────────────────────────
    with dpg.window(
        label="Proceed with Caution",
        modal=True,
        show=False,
        tag="caution_modal",
        no_resize=True,
        width=415,
        pos=(243, 258),
    ):
        dpg.add_text("Caution", color=CAUTION_C)
        dpg.add_separator()
        dpg.add_spacer(height=8)
        dpg.add_text(
            "This command will modify files or system state.\n"
            "It should be reversible, but review it carefully first.",
            color=TEXT,
            wrap=375,
        )
        dpg.add_spacer(height=12)
        with dpg.group(horizontal=True):
            dpg.add_button(
                label=" Proceed",
                callback=_on_confirm_run,
                width=110,
                height=34,
            )
            dpg.add_spacer(width=10)
            dpg.add_button(label=" Cancel", callback=_on_cancel, width=100, height=34)


# ── Entry point ───────────────────────────────────────────────────────────────
def main():
    dpg.create_context()

    # Load system fonts (graceful fallback to Dear PyGui's built-in if unavailable)
    mono_font = None
    with dpg.font_registry():
        try:
            if sys.platform == "win32":
                ui_f   = dpg.add_font("C:/Windows/Fonts/segoeui.ttf", 18)
                mono_f = dpg.add_font("C:/Windows/Fonts/consola.ttf", 16)
                dpg.bind_font(ui_f)
                mono_font = mono_f
            elif sys.platform == "darwin":
                ui_f = dpg.add_font("/System/Library/Fonts/Helvetica.ttc", 18)
                dpg.bind_font(ui_f)
                try:
                    mono_font = dpg.add_font("/System/Library/Fonts/Menlo.ttc", 16)
                except Exception:
                    pass
            else:
                # Common DejaVu paths on Linux
                for path in (
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
                ):
                    try:
                        ui_f = dpg.add_font(path, 18)
                        dpg.bind_font(ui_f)
                        break
                    except Exception:
                        pass
                for path in (
                    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
                ):
                    try:
                        mono_font = dpg.add_font(path, 16)
                        break
                    except Exception:
                        pass
        except Exception:
            pass  # use Dear PyGui's built-in font

    _build_global_theme()
    _build_ui(mono_font)

    dpg.create_viewport(
        title="Terminal AI",
        width=960,
        height=760,
        min_width=760,
        min_height=580,
    )
    dpg.setup_dearpygui()
    dpg.show_viewport()
    dpg.set_primary_window("root", True)
    dpg.set_viewport_resize_callback(_resize_panels)
    _resize_panels()   # apply correct heights immediately at startup
    dpg.start_dearpygui()
    dpg.destroy_context()


if __name__ == "__main__":
    main()
