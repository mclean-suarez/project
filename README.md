# Claude Agent SDK Demo

Python demos for single-agent and multi-agent patterns using the [Anthropic API](https://docs.anthropic.com/). All scripts use `claude-haiku-4-5` and support text, JSON, and streaming-JSON output formats.

## Setup

**Prerequisites:** Python 3.9, an Anthropic API key.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with your key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Verify connectivity:

```bash
python api_check.py
```

## Scripts

### `agent.py` — Single-agent agentic loop

A minimal agent with two tools: order status lookup and a calculator. Posts a user message, executes any `tool_use` blocks, feeds results back, and loops until `stop_reason == "end_turn"`.

```bash
python agent.py                    # human-readable output
python agent.py --format json      # structured JSON output
python agent.py --format stream-json  # newline-delimited JSON stream
```

### `multi_agent.py` — Three-tier multi-agent hierarchy

Demonstrates agent orchestration with a coordinator, sub-coordinator, and five domain subagents:

```
Coordinator
└── Sub-coordinator
    ├── order_agent    → lookup_order_status
    ├── calc_agent     → calculator
    ├── product_agent  → lookup_product  (SKU-001, SKU-002, SKU-003)
    ├── customer_agent → lookup_customer (CUST-001, CUST-002, CUST-003)
    └── returns_agent  → lookup_return_status (RET-001, RET-002, RET-003)
```

The coordinator delegates compound queries to the sub-coordinator and answers simple questions directly. Execution trace is printed to stdout at each delegation boundary.

```bash
python multi_agent.py                    # human-readable output with trace
python multi_agent.py --format json      # structured JSON output
python multi_agent.py --format stream-json  # newline-delimited JSON stream
```

## Mock data

All tools return hardcoded data — no external services are called. The order tool always returns a J&T Express delivery in Cagayan de Oro. Products, customers, and returns use the IDs listed in the hierarchy above.
