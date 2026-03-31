#!/usr/bin/env python3
"""
MQLoop MCP Server (Universal Edition)
Automates MQL5 creation, modification, compilation, and error-fix loops.
Supports WSL2 and Windows native environments with automatic detection.

Author: DoubleAces
Date: 2026-03-31
Discord: https://discord.com/channels/1084270069665759303/1084270069665759306
License: MIT
"""

import sys
import os
import json
import subprocess
import time
import re
import platform
from pathlib import Path
from datetime import datetime

# ============================================================
# Configuration (loaded from mqloop_config.json at startup)
# ============================================================
SCRIPT_DIR = Path(__file__).parent
CONFIG_PATH = SCRIPT_DIR / "mqloop_config.json"

META_EDITOR_PATH = ""
MAX_ITERATIONS = 30
CODING_RULES_PATH = SCRIPT_DIR / "mqloop_rules.md"
SOUND_FILE_NAME = "shining4.mp3"

def load_config():
    """Load user configuration from mqloop_config.json.
    Required fields: meta_editor_path
    Optional fields: max_iterations, sound_file_name
    """
    global META_EDITOR_PATH, MAX_ITERATIONS, SOUND_FILE_NAME

    if not CONFIG_PATH.exists():
        sys.stderr.write(
            f"ERROR: Configuration file not found: {CONFIG_PATH}\n"
            f"Create mqloop_config.json with the following format:\n"
            f'{{\n'
            f'  "meta_editor_path": "/path/to/metaeditor64.exe"\n'
            f'}}\n'
        )
        sys.exit(1)

    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        cfg = json.load(f)

    META_EDITOR_PATH = cfg.get("meta_editor_path", "")
    MAX_ITERATIONS = cfg.get("max_iterations", 30)
    SOUND_FILE_NAME = cfg.get("sound_file_name", "shining4.mp3")

    if not META_EDITOR_PATH:
        sys.stderr.write(
            "ERROR: meta_editor_path is required in mqloop_config.json\n"
        )
        sys.exit(1)

# ============================================================
# Environment detection (runs once at startup)
# ============================================================
# "wsl2"           : Linux under WSL2 (needs wslpath for Windows interop)
# "windows_native" : Python running directly on Windows
PLATFORM = "unknown"

def detect_platform():
    """Detect runtime environment at startup."""
    global PLATFORM
    if os.name == "nt":
        PLATFORM = "windows_native"
    elif "microsoft" in platform.uname().release.lower():
        PLATFORM = "wsl2"
    else:
        # Bare Linux — MetaEditor requires Wine or similar; not fully supported
        PLATFORM = "linux"

def to_windows_path(posix_path):
    """Convert a local path to a Windows-style path for MetaEditor."""
    path_str = str(posix_path)
    if PLATFORM == "windows_native":
        return path_str  # Already a Windows path
    if PLATFORM == "wsl2":
        try:
            result = subprocess.run(
                ["wslpath", "-w", path_str],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except FileNotFoundError:
            pass
        # Fallback: manual conversion for /mnt/<drive>/...
        m = re.match(r"^/mnt/([a-z])/(.*)$", path_str)
        if m:
            return f"{m.group(1).upper()}:\\{m.group(2).replace('/', '\\')}"
    return path_str

def normalize_path(path_str):
    r"""Normalize incoming paths to the format used by the current platform.
    On WSL2: convert C:\foo\bar -> /mnt/c/foo/bar
    On Windows native: leave as-is
    """
    if not path_str:
        return path_str

    if PLATFORM == "wsl2":
        m = re.match(r'^([A-Za-z]):[\\/](.*)$', path_str)
        if m:
            drive = m.group(1).lower()
            rest = m.group(2).replace('\\', '/')
            return f"/mnt/{drive}/{rest}"

    return path_str

# ============================================================
# Global state
# ============================================================
current_file = None
current_iteration = 0

# ============================================================
# Coding rules loader (autocompact countermeasure)
# ============================================================
def get_coding_rules():
    """Load coding rules from SKILL.md.
    Injected with every response to survive LLM context compaction.
    Returns empty string if the file does not exist.
    """
    try:
        if CODING_RULES_PATH.exists():
            with open(CODING_RULES_PATH, 'r', encoding='utf-8') as f:
                content = f.read()
                content = re.sub(r'^---\n.*?\n---\n', '', content, flags=re.DOTALL)
                return f"\n\n[Coding Rules]\n{content.strip()}"
    except Exception:
        pass
    return ""

# ============================================================
# Sound notification
# ============================================================
def play_sound():
    """Play a notification sound when a task completes.
    Adapts playback method based on detected platform.
    """
    try:
        script_dir = Path(__file__).parent
        sound_file = script_dir / SOUND_FILE_NAME
        if not sound_file.exists():
            return

        if PLATFORM == "wsl2":
            windows_path = to_windows_path(sound_file)
            subprocess.Popen(
                ['powershell.exe', '-c',
                 f'Add-Type -AssemblyName presentationCore; '
                 f'$player = New-Object System.Windows.Media.MediaPlayer; '
                 f'$player.Open([Uri]"{windows_path}"); '
                 f'while(-not $player.NaturalDuration.HasTimeSpan){{Start-Sleep -Milliseconds 100}}; '
                 f'$player.Play(); '
                 f'Start-Sleep -Seconds ([Math]::Ceiling($player.NaturalDuration.TimeSpan.TotalSeconds + 1))'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )

        elif PLATFORM == "windows_native":
            subprocess.Popen(
                ['powershell.exe', '-c',
                 f'Add-Type -AssemblyName presentationCore; '
                 f'$player = New-Object System.Windows.Media.MediaPlayer; '
                 f'$player.Open([Uri]"{sound_file}"); '
                 f'while(-not $player.NaturalDuration.HasTimeSpan){{Start-Sleep -Milliseconds 100}}; '
                 f'$player.Play(); '
                 f'Start-Sleep -Seconds ([Math]::Ceiling($player.NaturalDuration.TimeSpan.TotalSeconds + 1))'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )

        elif PLATFORM == "linux":
            # Try common Linux audio players
            for player_cmd in ["mpv", "ffplay", "paplay", "aplay"]:
                if subprocess.run(["which", player_cmd], capture_output=True).returncode == 0:
                    subprocess.Popen(
                        [player_cmd, str(sound_file)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                    break
    except Exception:
        pass

# ============================================================
# JSON-RPC transport
# ============================================================
def read_request():
    """Read a single JSON-RPC request from stdin."""
    line = sys.stdin.readline()
    if not line:
        return None
    return json.loads(line)

def write_response(req_id, result):
    """Send a JSON-RPC success response."""
    response = {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": result
    }
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()

def write_error(req_id, code, message):
    """Send a JSON-RPC error response."""
    response = {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {
            "code": code,
            "message": message
        }
    }
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()

# ============================================================
# MQL5 tool implementations
# ============================================================
def mql__create(params):
    """Prepare a new MQL5 file. The LLM should save it via mql__save with an appropriate filepath."""
    global current_file, current_iteration

    description = params.get("description", "")

    current_file = None
    current_iteration = 0

    coding_rules = get_coding_rules()

    return {
        "status": "ready",
        "message": (
            f"Ready to create a new MQL5 file.\n\n"
            f"Request: {description}\n\n"
            f"Generate the EA code and save it with mql__save (specify filepath).{coding_rules}"
        )
    }

def mql__modify(params):
    """Load an existing MQL5 file for modification."""
    global current_file, current_iteration

    filepath = params.get("filepath", "")
    request = params.get("request", "")

    filepath = normalize_path(filepath)

    if not filepath:
        return {"status": "error", "message": "No filepath specified."}

    path = Path(filepath)
    if not path.exists():
        return {"status": "error", "message": f"File not found: {filepath}"}

    current_file = str(path)
    current_iteration = 0

    try:
        with open(path, 'r', encoding='utf-8') as f:
            current_code = f.read()
    except Exception as e:
        return {"status": "error", "message": f"Failed to read file: {e}"}

    coding_rules = get_coding_rules()

    return {
        "status": "ready",
        "filepath": current_file,
        "current_code": current_code,
        "message": (
            f"File loaded.\n\n"
            f"Request: {request}\n\n"
            f"Edit the code and save with mql__save.{coding_rules}"
        )
    }

def mql__save(params):
    """Save code to a file."""
    global current_file

    code = params.get("code", "")
    filepath = params.get("filepath", current_file)

    filepath = normalize_path(filepath)

    if not filepath:
        return {"status": "error", "message": "No target filepath specified."}

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(code)
        current_file = filepath
        return {
            "status": "saved",
            "filepath": filepath,
            "message": "Code saved. Run mql__compile to compile."
        }
    except Exception as e:
        return {"status": "error", "message": f"Save failed: {e}"}

def mql__compile(params):
    """Compile the MQL5 file and check for errors."""
    global current_file, current_iteration

    filepath = params.get("filepath", current_file)
    filepath = normalize_path(filepath)

    if not filepath:
        return {"status": "error", "message": "No target filepath specified."}

    current_iteration += 1
    if current_iteration > MAX_ITERATIONS:
        play_sound()
        return {
            "status": "error",
            "message": f"Reached maximum iteration count ({MAX_ITERATIONS})."
        }

    windows_path = to_windows_path(filepath)

    cmd = [META_EDITOR_PATH, f'/compile:{windows_path}', '/log']

    try:
        subprocess.run(cmd, capture_output=True, text=True, shell=False)
        time.sleep(2)  # Wait for log file generation

        log_file = Path(filepath).with_suffix('.log')

        if log_file.exists():
            try:
                with open(log_file, 'r', encoding='utf-16-le') as f:
                    log_content = f.read()
            except Exception:
                with open(log_file, 'r', encoding='utf-8') as f:
                    log_content = f.read()

            errors = parse_errors(log_content)

            if not errors:
                try:
                    play_sound()
                    return {
                        "status": "success",
                        "message": (
                            f"Compilation succeeded! (iterations: {current_iteration})\n"
                            f"No errors found."
                        ),
                        "iterations": current_iteration
                    }
                finally:
                    current_iteration = 0
            else:
                # Autocompact countermeasure: return full source code every time
                with open(filepath, 'r', encoding='utf-8') as f:
                    current_code = f.read()

                error_text = format_errors(errors)

                return {
                    "status": "error",
                    "errors": errors,
                    "current_code": current_code,
                    "iteration": current_iteration,
                    "message": (
                        f"Compilation error (iteration {current_iteration}/{MAX_ITERATIONS})\n\n"
                        f"{error_text}\n\n"
                        f"Fix the errors, save with mql__save, then run mql__compile again."
                    )
                }
        else:
            return {"status": "error", "message": "Log file was not generated."}

    except Exception as e:
        return {"status": "error", "message": f"Compilation failed: {e}"}

# ============================================================
# Error parsing (MetaEditor log format)
# ============================================================
def parse_errors(log_content):
    """Parse compilation errors from MetaEditor log output."""
    errors = []
    pattern = r'([^(]+)\((\d+),(\d+)\)\s*:\s*error\s+(\d+):\s*(.+)'
    matches = re.findall(pattern, log_content)

    for match in matches:
        errors.append({
            "file": match[0],
            "line": int(match[1]),
            "column": int(match[2]),
            "code": int(match[3]),
            "message": match[4].strip()
        })

    return errors

def format_errors(errors):
    """Format parsed errors into a human-readable string."""
    text = "[Errors detected]"
    for i, err in enumerate(errors[:5], 1):
        text += f"\n{i}. Error {err['code']}: {err['message']}"
        text += f"\n   Location: line {err['line']}, column {err['column']}"

    if len(errors) > 5:
        text += f"\n\n... and {len(errors) - 5} more error(s)"

    return text

# ============================================================
# MCP main loop
# ============================================================
def main():
    detect_platform()
    load_config()

    while True:
        req = read_request()
        if not req:
            break

        method = req.get("method")
        req_id = req.get("id")
        params = req.get("params", {})

        if method == "initialize":
            write_response(req_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "mqloop",
                    "version": "2.0.0"
                }
            })

        elif method == "tools/list":
            write_response(req_id, {
                "tools": [
                    {
                        "name": "mql__create",
                        "description": "Create a new MQL5 file",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "description": {"type": "string", "description": "Description of the EA to create"}
                            }
                        }
                    },
                    {
                        "name": "mql__modify",
                        "description": "Modify an existing MQL5 file",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "filepath": {"type": "string", "description": "File path (optional)"},
                                "request": {"type": "string", "description": "Modification request"}
                            }
                        }
                    },
                    {
                        "name": "mql__save",
                        "description": "Save code to file",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "code": {"type": "string", "description": "MQL5 source code"},
                                "filepath": {"type": "string", "description": "Target path (optional)"}
                            }
                        }
                    },
                    {
                        "name": "mql__compile",
                        "description": "Compile and check for errors",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "filepath": {"type": "string", "description": "File path (optional)"}
                            }
                        }
                    }
                ]
            })

        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            handler = {
                "mql__create": mql__create,
                "mql__modify": mql__modify,
                "mql__save": mql__save,
                "mql__compile": mql__compile,
            }.get(tool_name)

            if handler:
                result = handler(arguments)
                write_response(req_id, {
                    "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]
                })
            else:
                write_error(req_id, -32601, f"Unknown tool: {tool_name}")

        elif method == "mcp__healthCheck":
            write_response(req_id, {"status": "ok"})

        elif method == "mcp__listMethods":
            write_response(req_id, [
                "mql__create", "mql__modify", "mql__save", "mql__compile"
            ])

        elif method == "mcp__describe":
            descriptions = {
                "mql__create": "Create a new MQL5 file (description: EA description)",
                "mql__modify": "Modify an existing MQL5 file (filepath: optional, request: modification details)",
                "mql__save": "Save code to file (code: MQL5 source, filepath: optional)",
                "mql__compile": "Compile and check for errors (filepath: optional)"
            }
            method_name = params.get("method", "")
            write_response(req_id, {
                "description": descriptions.get(method_name, "Unknown method")
            })

        # Direct method calls (legacy compatibility)
        elif method in ("mql__create", "mql__modify", "mql__save", "mql__compile"):
            handler = {
                "mql__create": mql__create,
                "mql__modify": mql__modify,
                "mql__save": mql__save,
                "mql__compile": mql__compile,
            }[method]
            result = handler(params)
            write_response(req_id, result)

        else:
            write_error(req_id, -32601, f"Unknown method: {method}")

if __name__ == "__main__":
    main()
