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

# Run the single-agent tool-use demo
python agent.py

# Run the multi-agent hierarchy demo
python multi_agent.py
```

## CI

There is no CI pipeline yet. When one is added, it should:

- Use Python 3.9
- Install dependencies from `requirements.txt` via `pip install -r requirements.txt`
- Run `python api_check.py` as a connectivity/smoke test (requires `ANTHROPIC_API_KEY` as a CI secret)
- The scripts have no test suite — `api_check.py` serves as the only automated health check

`ANTHROPIC_API_KEY` must be stored as a repository secret and injected into the CI environment. Do not commit it or echo it in logs.

## Architecture

Three standalone scripts — no shared modules or package structure. All call `load_dotenv()` on startup and instantiate `anthropic.Anthropic()`, which picks up `ANTHROPIC_API_KEY` from the environment or `.env` file. All use model `claude-haiku-4-5`.

**`api_check.py`** — sanity-check utility that runs three sequential checks: key presence, API reachability (`client.models.list()`), and a live inference round-trip. Exits non-zero if any check fails.

**`agent.py`** — minimal single-agent agentic loop. Posts a user message, appends each assistant turn to conversation history, executes `tool_use` blocks via `execute_tool()`, and feeds results back as `tool_result` turns. Terminates when `stop_reason == "end_turn"`. Two stub tools: `lookup_order_status` (hardcoded mock J&T shipping status) and `calculator` (`eval` with empty builtins).

**`multi_agent.py`** — three-tier multi-agent hierarchy demonstrating agent orchestration:

- **5 leaf subagents** — each owns one domain and one tool:
  - `order_agent` → `lookup_order_status` (mock J&T shipping data)
  - `calc_agent` → `calculator` (`eval` with empty builtins)
  - `product_agent` → `lookup_product` (hardcoded SKU catalogue: SKU-001/002/003)
  - `customer_agent` → `lookup_customer` (hardcoded customer records: CUST-001/002/003)
  - `returns_agent` → `lookup_return_status` (hardcoded return records: RET-001/002/003)

- **Sub-coordinator** — receives a task, delegates to subagents via five `delegate_*` tools, collects results, and returns a concise summary.

- **Coordinator** (top-level entry point) — handles user messages; delegates compound queries to the sub-coordinator via `delegate_to_sub_coordinator`, or answers simple questions directly.

Execution trace is printed to stdout at each delegation boundary (`[coordinator] →`, `[sub-coord] →`, `[*_agent] ←`) so the call chain is visible.
