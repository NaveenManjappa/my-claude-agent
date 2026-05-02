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

On Windows, stdout must be UTF-8 (already set via `sys.stdout.reconfigure(encoding="utf-8")` in `research_agent.py`) because Claude responses contain Unicode characters that the default CP1252 codec cannot encode.

## Architecture

The project has two files:

- **`agent.py`** — entry point; calls `asyncio.run(main())` from `research_agent.py`.
- **`research_agent.py`** — all logic. Uses the `claude_agent_sdk` `query()` function, which is **stateless**: each call is an independent, single-turn query with no shared conversation history.

### How a query works

`run_research_query()` creates a `ClaudeAgentOptions` (system prompt + model) and calls `query(prompt, options)`, which returns an async generator yielding two message types:
- `AssistantMessage` — contains `content: list[TextBlock]`; print `block.text` for each.
- `ResultMessage` — contains `total_cost_usd`, `usage` (input/output tokens), and `duration_ms`.

### Extending the agent

To add new research topics, append `(prompt_string, label_string)` tuples to `PROTEIN_DIGESTION_QUERIES` in `research_agent.py`. To change the model, update the `model` field in `ClaudeAgentOptions` inside `run_research_query()`. The system prompt is defined as `SYSTEM_PROMPT` at module level.
