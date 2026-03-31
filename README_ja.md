# MQLoop

## 目的

LLM対応コーディングツールでMQL5開発を自動化するMCPサーバーです。
睡眠時間を増加させます。

## 動作

MQLoopはコンパイル修正ループを提供します。LLMがMQL5コードを生成し、MQLoopがMetaEditorでコンパイルし、エラーを解析してLLMにフィードバックし、自動修正させます。コンパイルが成功するか、最大回数に達するまでループを繰り返します。

## 動作要件

- **MetaTrader 5** がインストール済み（`metaeditor64.exe`を使用）
- **Python 3.8以上**
- **Windows**（ネイティブ または WSL2）— MetaEditorはWindows専用

## ファイル構成

| ファイル | 説明 |
|---|---|
| `MQLoop.py` | MCPサーバー本体 |
| `mqloop_config.json` | ユーザー設定（必須） |
| `mqloop_rules.md` | LLMに注入するコーディング規則（任意） |

## セットアップ

### 0. ファイル配置
- MQLoop.py
- mqloop_rules.md
- mqloop_config.json
- sound.mp3 (mqloop_config.json内で指定した音声ファイル)

を、全て同一ディレクトリ内に配置してください。

- mqloop_rules.md
- sound.mp3
は無くても動作します。

### 1. `mqloop_config.json` の設定

`MQLoop.py`と同じディレクトリにある`mqloop_config.json`を編集してください。

```json
{
    "meta_editor_path": "/path/to/metaeditor64.exe",
    "max_iterations": 30,
    "sound_file_name": "sound.mp3"
}
```

**必須:**
- `meta_editor_path` — `metaeditor64.exe`のフルパス

**任意:**
- `max_iterations` — コンパイル修正ループの最大回数（デフォルト: 30）
- `sound_file_name` — 完了時に再生する音声ファイル名（同じディレクトリに配置。デフォルト: `sound.mp3`）。MediaPlayer対応ファイルを再生します。（例：wav,mp3,wma等）　ファイルが存在しない場合、音は鳴りません。

**環境別のパス記述例:**

WSL2の場合:
```json
{
    "meta_editor_path": "/mnt/c/Program Files/MetaTrader 5/metaeditor64.exe"
}
```

Windows ネイティブの場合:
```json
{
    "meta_editor_path": "C:\\Program Files\\MetaTrader 5\\metaeditor64.exe"
}
```

### 2. MCPサーバーとして登録

お使いのLLMツールのMCP設定にMQLoopを追加してください。
それぞれのLLMツールにMCP設定コマンドがある場合はそれを利用するのが安全です。

**Claude Codeの場合**
WSL2環境にpython3がインストールされている場合の具体例。
pathとpythonは御自身の環境によって変更してください。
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
各ツールのMCP設定ドキュメントを参照してください。サーバーコマンドは共通です:
```
python3 /path/to/MQLoop.py
```

### 3. コーディング規則（任意）

`MQLoop.py`と同じディレクトリに`mqloop_rules.md`を作成すると、コーディング規則を定義できます。内容はLLMへの全レスポンスに自動的に注入されるため、コンテキスト圧縮後もルールが保持されます。

記述例:
```markdown
- メンバーアクセスにはポインタ演算子(->)ではなくドット演算子(.)を使用する。
- 変更可能な変数は各関数・クラスの先頭にまとめる。
- ファイルの先頭にコードの目的・解説、使用方法を記載する。
```

## ツール一覧

MQLoopはMCP経由で4つのツールを提供します:

| ツール | 説明 |
|---|---|
| `mql__create` | 新しいMQL5ファイルの作成を開始。説明を渡すとLLMがコードを生成し、`mql__save`で保存します。 |
| `mql__modify` | 既存の`.mq5`ファイルを読み込んで修正。`filepath`の指定が必要です。 |
| `mql__save` | 生成・修正したコードをファイルに保存。`code`と`filepath`の指定が必要です。 |
| `mql__compile` | MetaEditorでコンパイルし結果を返します。エラー時はエラー詳細とソースコード全文を返し、LLMが修正できるようにします。 |

## 動作の流れ

```
LLMがコードを生成
        |
        v
  mql__save  -->  file.mq5
        |
        v
  mql__compile  -->  MetaEditor
        |
        v
   エラー? ----あり----> エラー情報 + ソースコードをLLMに返す
        |                        |
       なし                      v
        |                LLMがコードを修正
        v                        |
   コンパイル成功!                v
   (音声再生)             mql__save（ループ）
```

コンパイルが成功するか、`max_iterations`に達するまで自動的にループが続きます。

## 対応環境

| 環境 | 状態 |
|---|---|
| WSL2 | 対応（自動検出） |
| Windows ネイティブ | 対応（自動検出） |
| Linux（単体） | 非対応（MetaEditorにWindowsが必要） |
| macOS | 非対応（MetaEditorにWindowsが必要） |

## 作者

DoubleAces — 2026-03-31
Discord: https://discord.com/channels/1084270069665759303/1084270069665759306

## ライセンス

MIT
