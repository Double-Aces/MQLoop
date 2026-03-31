# MQLoop

## Purpose

MCP server that automates MQL5 development with any LLM-powered coding tool.
Increases your sleep time.

## How it works

MQLoop provides a compile-fix loop: your LLM generates MQL5 code, MQLoop compiles it via MetaEditor, parses errors, and feeds them back to the LLM for automatic correction — up to 30 iterations until the code compiles cleanly.

## Requirements

- **MetaTrader 5** installed (provides `metaeditor64.exe`)
- **Python 3.8+**
- **Windows** (native or WSL2) — MetaEditor is Windows-only

## Files

| File | Description |
|---|---|
| `MQLoop.py` | MCP server (main program) |
| `mqloop_config.json` | User configuration (required) |
| `mqloop_rules.md` | Coding rules injected into LLM context (optional) |

## Setup

### 0. File placement

Place all files in the same directory:

- MQLoop.py
- mqloop_rules.md
- mqloop_config.json
- sound.mp3 (sound file specified in mqloop_config.json)

- mqloop_rules.md
- sound.mp3
are optional — the server works without them.

### 1. Configure `mqloop_config.json`

Edit `mqloop_config.json` in the same directory as `MQLoop.py`:

```json
{
    "meta_editor_path": "/path/to/metaeditor64.exe",
    "max_iterations": 30,
    "sound_file_name": "sound.mp3"
}
```

**Required:**
- `meta_editor_path` — Full path to `metaeditor64.exe`

**Optional:**
- `max_iterations` — Max compile-fix loop count (default: 30)
- `sound_file_name` — Sound file to play on completion (place in same directory; default: `sound.mp3`). Plays any MediaPlayer-compatible format (e.g., wav, mp3, wma). If the file does not exist, no sound is played.

**Path examples by environment:**

WSL2:
```json
{
    "meta_editor_path": "/mnt/c/Program Files/MetaTrader 5/metaeditor64.exe"
}
```

Windows native:
```json
{
    "meta_editor_path": "C:\\Program Files\\MetaTrader 5\\metaeditor64.exe"
}
```

### 2. Register as an MCP server

Add MQLoop to your LLM tool's MCP configuration.
If your LLM tool provides a CLI command for MCP setup, it is recommended to use that.

**Claude Code (CLI command)**
Example for WSL2 with python3 installed.
Adjust the path and python command to match your environment.
```
claude mcp add --scope user MQLoop python3 /mnt/e/MQLoop/MQLoop.py
```

**Claude Code** (`.mcp.json`):
```json
{
    "mcpServers": {
        "mqloop": {
            "command": "python3",
            "args": ["/path/to/MQLoop.py"]
        }
    }
}
```

**Cursor** (`.cursor/mcp.json`):
```json
{
    "mcpServers": {
        "mqloop": {
            "command": "python3",
            "args": ["/path/to/MQLoop.py"]
        }
    }
}
```

**Cline** (`cline_mcp_settings.json`):
```json
{
    "mcpServers": {
        "mqloop": {
            "command": "python3",
            "args": ["/path/to/MQLoop.py"]
        }
    }
}
```

**Windsurf / Continue.dev / Codex CLI / Gemini CLI:**
Refer to each tool's MCP configuration documentation. The server command is the same:
```
python3 /path/to/MQLoop.py
```

### 3. Coding rules (optional)

Create `mqloop_rules.md` in the same directory as `MQLoop.py` to define coding conventions. The content is automatically injected into every LLM response, ensuring the rules persist even after context compaction.

Example:
```markdown
- Use dot operator (.) instead of pointer operator (->) for all member access.
- Place configurable variables at the top of each function/class.
- Include a description and usage instructions at the top of every file.
```

## Tools

MQLoop exposes 4 tools via MCP:

| Tool | Description |
|---|---|
| `mql__create` | Initialize a new MQL5 file. Provide a description; the LLM generates code and saves via `mql__save`. |
| `mql__modify` | Load an existing `.mq5` file for modification. Requires `filepath`. |
| `mql__save` | Save generated/modified code to a file. Requires `code` and `filepath`. |
| `mql__compile` | Compile via MetaEditor and return results. On error, returns error details and full source code for the LLM to fix. |

## Workflow

```
LLM generates code
        |
        v
  mql__save  -->  file.mq5
        |
        v
  mql__compile  -->  MetaEditor
        |
        v
   Errors? ----yes----> Return errors + source to LLM
        |                        |
        no                       v
        |                LLM fixes code
        v                        |
   Success!                      v
   (sound plays)          mql__save (loop back)
```

The loop continues automatically until compilation succeeds or `max_iterations` is reached.

## Platform support

| Environment | Status |
|---|---|
| WSL2 | Fully supported (auto-detected) |
| Windows native | Fully supported (auto-detected) |
| Linux (bare) | Not supported (MetaEditor requires Windows) |
| macOS | Not supported (MetaEditor requires Windows) |

## Author

DoubleAces — 2026-03-31
Discord: https://discord.com/channels/1084270069665759303/1084270069665759306

## License

MIT
