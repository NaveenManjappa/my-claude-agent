# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

Copy `.env.example` to `.env` and set your Anthropic API key:
```
ANTHROPIC_API_KEY=sk-ant-...
```

Install dependencies into the virtual environment:
```bash
.venv/Scripts/pip install -r requirements.txt
```

## Running the Agent

```bash
.venv/Scripts/python agent.py
```

On Windows, stdout must be UTF-8 (`sys.stdout.reconfigure(encoding="utf-8")` is set at module level in both agent files) because Claude responses can contain Unicode characters the default CP1252 codec cannot encode.

## Architecture

### Files

| File | Purpose |
|---|---|
| `agent.py` | Entry point — `asyncio.run(main())` from `conversational_agent.py` |
| `conversational_agent.py` | **Primary agent** — stateful multi-turn conversations via `ClaudeSDKClient` |
| `research_agent.py` | Reference implementation — stateless one-shot queries via `query()` |

### Two SDK modes: stateless vs stateful

**`query()` — stateless** (`research_agent.py`)

Each call creates a fresh session. No context carries over between calls. The function returns an async generator:
- `AssistantMessage` — `content: list[TextBlock]`; print `block.text`
- `ResultMessage` — `total_cost_usd`, `usage`, `duration_ms`

**`ClaudeSDKClient` — stateful** (`conversational_agent.py`)

A persistent session survives across multiple `.query()` calls. Claude sees the full conversation history on every turn. Use as an async context manager:

```python
async with ClaudeSDKClient(options=ClaudeAgentOptions(...)) as client:
    await client.query("First question")
    async for msg in client.receive_response():
        ...  # AssistantMessage, ResultMessage

    await client.query("Follow-up — Claude remembers the first answer")
    async for msg in client.receive_response():
        ...
```

Key `ClaudeSDKClient` methods:
- `query(prompt)` — send the next user turn
- `receive_response()` — async iterator yielding messages until `ResultMessage`
- `interrupt()` — abort the current response mid-stream
- `set_model(model)` / `set_permission_mode(mode)` — reconfigure mid-session

### Session persistence

Sessions are stored on disk by the SDK. `ResultMessage.session_id` identifies the session.

```python
# Resume a prior session by ID
options = ClaudeAgentOptions(resume=session_id, ...)

# Continue the most recent session
options = ClaudeAgentOptions(continue_conversation=True, ...)

# List recent sessions
from claude_agent_sdk import list_sessions, get_session_messages
sessions = list_sessions(limit=5)
messages = get_session_messages(session_id=session_id, limit=20)
```

### conversational_agent.py examples

The file contains three self-contained examples that run in sequence:

1. **`example_1_multi_turn()`** — Four-turn conversation on protein digestion / pancreatitis. Each question builds on the previous answer; Claude is never re-briefed.
2. **`example_2_resume(session_id)`** — Resumes Example 1's session in a new client context. Claude has full memory of the prior turns without any prompting.
3. **`example_3_history(session_id)`** — Calls `list_sessions()` and `get_session_messages()` to inspect metadata and message content programmatically.

### ClaudeAgentOptions key fields

| Field | Type | Purpose |
|---|---|---|
| `model` | `str` | Model ID, e.g. `"claude-haiku-4-5-20251001"` |
| `system_prompt` | `str` | System prompt for the session |
| `resume` | `str` | Session ID to resume |
| `continue_conversation` | `bool` | Resume the most recent session |
| `max_turns` | `int` | Cap the number of agent turns |
| `max_budget_usd` | `float` | Spend cap for the session |
| `can_use_tool` | `Callable` | Hook to approve/deny individual tool calls |
