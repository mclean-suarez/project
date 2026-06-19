# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Environment

Python 3.9, managed via a local `.venv`. Activate it before running anything:

```bash
source .venv/bin/activate
```

Requires `ANTHROPIC_API_KEY` — set it in a `.env` file (loaded automatically via `python-dotenv`) or export it in the shell. A `.env` file is present and `.gitignored`.

## Running the scripts

```bash
# Verify the API key and connectivity
python api_check.py

# Run the tool-use agent demo
python agent.py
```

## Architecture

Two standalone scripts — no shared modules or package structure.

**`api_check.py`** — sanity-check utility that runs three sequential checks: key presence, API reachability (`client.models.list()`), and a live inference round-trip. Exits non-zero if any check fails.

**`agent.py`** — minimal agentic loop using the Anthropic SDK directly (no framework). Model: `claude-haiku-4-5`. The loop posts a user message, appends each assistant turn to the conversation history, executes any `tool_use` blocks by calling `execute_tool()`, then feeds results back as a `tool_result` user turn. It terminates when `stop_reason == "end_turn"`. Two stub tools are registered: `lookup_order_status` (returns a hardcoded mock shipping status) and `calculator` (uses `eval` with an empty builtins dict).

Both scripts call `load_dotenv()` on startup and then instantiate `anthropic.Anthropic()`, which picks up `ANTHROPIC_API_KEY` from the environment or `.env` file.
