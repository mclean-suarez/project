import argparse
import json
import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic()
MODEL = "claude-haiku-4-5"
_quiet = False

# ---------------------------------------------------------------------------
# Subagent: order lookup
# ---------------------------------------------------------------------------

order_tools = [
    {
        "name": "lookup_order_status",
        "description": "Returns current status, carrier, and location for an order.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
            },
            "required": ["order_id"],
        },
    }
]


def _execute_order_tool(name: str, input: dict) -> str:
    if name == "lookup_order_status":
        return (
            f"Order {input['order_id']} has arrived at J&T CDO Hub. "
            "Carrier: J&T Express. Current Location: Cagayan de Oro Hub. "
            "Status: Arrived at hub — out for delivery soon. "
            "Delivery Rider: Elton Escudero. Contact: 09267753545."
        )
    return f"Unknown tool: {name}"


def order_agent(order_id: str) -> str:
    messages = [{"role": "user", "content": f"What is the status of order {order_id}?"}]
    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=1024, tools=order_tools, messages=messages
        )
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")
        if resp.stop_reason == "tool_use":
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": _execute_order_tool(b.name, b.input),
                    }
                    for b in resp.content if b.type == "tool_use"
                ],
            })


# ---------------------------------------------------------------------------
# Subagent: calculator
# ---------------------------------------------------------------------------

calc_tools = [
    {
        "name": "calculator",
        "description": "Evaluate a basic math expression.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "e.g. '250 + 35'"},
            },
            "required": ["expression"],
        },
    }
]


def _execute_calc_tool(name: str, input: dict) -> str:
    if name == "calculator":
        try:
            return str(eval(input["expression"], {"__builtins__": {}}))
        except Exception as e:
            return f"Error: {e}"
    return f"Unknown tool: {name}"


def calc_agent(expression: str) -> str:
    messages = [{"role": "user", "content": f"Calculate: {expression}"}]
    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=256, tools=calc_tools, messages=messages
        )
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")
        if resp.stop_reason == "tool_use":
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": _execute_calc_tool(b.name, b.input),
                    }
                    for b in resp.content if b.type == "tool_use"
                ],
            })


# ---------------------------------------------------------------------------
# Subagent: product info
# ---------------------------------------------------------------------------

product_tools = [
    {
        "name": "lookup_product",
        "description": "Returns name, description, and unit price for a product SKU.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sku": {"type": "string"},
            },
            "required": ["sku"],
        },
    }
]

_PRODUCTS = {
    "SKU-001": {"name": "Wireless Headphones", "description": "Over-ear noise-cancelling headphones.", "price": 2500},
    "SKU-002": {"name": "USB-C Hub",            "description": "7-in-1 USB-C hub with HDMI and PD.",   "price": 850},
    "SKU-003": {"name": "Mechanical Keyboard",  "description": "TKL keyboard, Cherry MX Red switches.", "price": 3200},
}


def _execute_product_tool(name: str, input: dict) -> str:
    if name == "lookup_product":
        p = _PRODUCTS.get(input["sku"].upper())
        if not p:
            return f"Product {input['sku']} not found."
        return (
            f"SKU: {input['sku'].upper()} | Name: {p['name']} | "
            f"Description: {p['description']} | Price: ₱{p['price']:.2f}"
        )
    return f"Unknown tool: {name}"


def product_agent(sku: str) -> str:
    messages = [{"role": "user", "content": f"Get details for product SKU {sku}."}]
    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=512, tools=product_tools, messages=messages
        )
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")
        if resp.stop_reason == "tool_use":
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": _execute_product_tool(b.name, b.input),
                    }
                    for b in resp.content if b.type == "tool_use"
                ],
            })


# ---------------------------------------------------------------------------
# Subagent: customer profile
# ---------------------------------------------------------------------------

customer_tools = [
    {
        "name": "lookup_customer",
        "description": "Returns name, email, and shipping address for a customer ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"},
            },
            "required": ["customer_id"],
        },
    }
]

_CUSTOMERS = {
    "CUST-001": {"name": "Maria Santos",  "email": "maria@example.com",  "address": "123 Rizal St, Cebu City"},
    "CUST-002": {"name": "Juan Dela Cruz", "email": "juan@example.com",   "address": "456 Mabini Ave, Manila"},
    "CUST-003": {"name": "Ana Reyes",      "email": "ana@example.com",    "address": "789 Quezon Blvd, Davao"},
}


def _execute_customer_tool(name: str, input: dict) -> str:
    if name == "lookup_customer":
        c = _CUSTOMERS.get(input["customer_id"].upper())
        if not c:
            return f"Customer {input['customer_id']} not found."
        return (
            f"Customer ID: {input['customer_id'].upper()} | Name: {c['name']} | "
            f"Email: {c['email']} | Address: {c['address']}"
        )
    return f"Unknown tool: {name}"


def customer_agent(customer_id: str) -> str:
    messages = [{"role": "user", "content": f"Get profile for customer {customer_id}."}]
    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=512, tools=customer_tools, messages=messages
        )
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")
        if resp.stop_reason == "tool_use":
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": _execute_customer_tool(b.name, b.input),
                    }
                    for b in resp.content if b.type == "tool_use"
                ],
            })


# ---------------------------------------------------------------------------
# Subagent: returns & refunds
# ---------------------------------------------------------------------------

returns_tools = [
    {
        "name": "lookup_return_status",
        "description": "Returns the current status of a return or refund request.",
        "input_schema": {
            "type": "object",
            "properties": {
                "return_id": {"type": "string"},
            },
            "required": ["return_id"],
        },
    }
]

_RETURNS = {
    "RET-001": {"order_id": "12345", "status": "Refund approved", "amount": 2500, "eta": "3-5 business days"},
    "RET-002": {"order_id": "67890", "status": "Item received at warehouse, inspection in progress", "amount": 850, "eta": "5-7 business days"},
    "RET-003": {"order_id": "11111", "status": "Refund processed", "amount": 3200, "eta": "Already credited"},
}


def _execute_returns_tool(name: str, input: dict) -> str:
    if name == "lookup_return_status":
        r = _RETURNS.get(input["return_id"].upper())
        if not r:
            return f"Return {input['return_id']} not found."
        return (
            f"Return ID: {input['return_id'].upper()} | Order: {r['order_id']} | "
            f"Status: {r['status']} | Refund Amount: ₱{r['amount']:.2f} | ETA: {r['eta']}"
        )
    return f"Unknown tool: {name}"


def returns_agent(return_id: str) -> str:
    messages = [{"role": "user", "content": f"What is the status of return request {return_id}?"}]
    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=512, tools=returns_tools, messages=messages
        )
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")
        if resp.stop_reason == "tool_use":
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": _execute_returns_tool(b.name, b.input),
                    }
                    for b in resp.content if b.type == "tool_use"
                ],
            })


# ---------------------------------------------------------------------------
# Sub-coordinator (manages subagents)
# ---------------------------------------------------------------------------

sub_coordinator_tools = [
    {
        "name": "delegate_order_lookup",
        "description": "Delegate an order status query to the order-lookup subagent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "Order ID to look up."},
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "delegate_calculation",
        "description": "Delegate a math calculation to the calculator subagent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "Math expression to evaluate."},
            },
            "required": ["expression"],
        },
    },
    {
        "name": "delegate_product_lookup",
        "description": "Delegate a product detail query (name, description, price) to the product subagent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sku": {"type": "string", "description": "Product SKU to look up."},
            },
            "required": ["sku"],
        },
    },
    {
        "name": "delegate_customer_lookup",
        "description": "Delegate a customer profile query to the customer subagent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string", "description": "Customer ID to look up."},
            },
            "required": ["customer_id"],
        },
    },
    {
        "name": "delegate_return_lookup",
        "description": "Delegate a return or refund status query to the returns subagent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "return_id": {"type": "string", "description": "Return request ID to look up."},
            },
            "required": ["return_id"],
        },
    },
]


def _dispatch_subagent(name: str, input: dict) -> str:
    if name == "delegate_order_lookup":
        if not _quiet: print(f"  [sub-coord]    → order_agent(order_id={input['order_id']!r})")
        result = order_agent(input["order_id"])
        if not _quiet: print(f"  [order_agent]  ← {result[:80]}...")
        return result
    if name == "delegate_calculation":
        if not _quiet: print(f"  [sub-coord]    → calc_agent(expression={input['expression']!r})")
        result = calc_agent(input["expression"])
        if not _quiet: print(f"  [calc_agent]   ← {result}")
        return result
    if name == "delegate_product_lookup":
        if not _quiet: print(f"  [sub-coord]    → product_agent(sku={input['sku']!r})")
        result = product_agent(input["sku"])
        if not _quiet: print(f"  [product_agent] ← {result[:80]}...")
        return result
    if name == "delegate_customer_lookup":
        if not _quiet: print(f"  [sub-coord]    → customer_agent(customer_id={input['customer_id']!r})")
        result = customer_agent(input["customer_id"])
        if not _quiet: print(f"  [customer_agent] ← {result[:80]}...")
        return result
    if name == "delegate_return_lookup":
        if not _quiet: print(f"  [sub-coord]    → returns_agent(return_id={input['return_id']!r})")
        result = returns_agent(input["return_id"])
        if not _quiet: print(f"  [returns_agent] ← {result[:80]}...")
        return result
    return f"Unknown tool: {name}"


def sub_coordinator_agent(task: str) -> str:
    messages = [{"role": "user", "content": task}]

    while True:
        resp = client.messages.create(
            model=MODEL,
            max_tokens=2048,
            system=(
                "You are a sub-coordinator. Execute the task by delegating to the "
                "appropriate subagent tools (orders, calculator, products, customers, returns) "
                "and return a concise summary of the results."
            ),
            tools=sub_coordinator_tools,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")

        if resp.stop_reason == "tool_use":
            results = []
            for b in resp.content:
                if b.type == "tool_use":
                    result = _dispatch_subagent(b.name, b.input)
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": results})


# ---------------------------------------------------------------------------
# Coordinator agent (top-level entry point)
# ---------------------------------------------------------------------------

coordinator_tools = [
    {
        "name": "delegate_to_sub_coordinator",
        "description": (
            "Delegate a task requiring order lookups, calculations, or both "
            "to the sub-coordinator."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "Full task description for the sub-coordinator."},
            },
            "required": ["task"],
        },
    },
]


def _dispatch_sub_coordinator(name: str, input: dict) -> str:
    if name == "delegate_to_sub_coordinator":
        if not _quiet: print(f"  [coordinator]  → sub_coordinator({input['task'][:60]!r}...)")
        result = sub_coordinator_agent(input["task"])
        if not _quiet: print(f"  [sub-coord]    ← {result[:80]}...")
        return result
    return f"Unknown tool: {name}"


def coordinator_agent(user_message: str) -> str:
    messages = [{"role": "user", "content": user_message}]

    while True:
        resp = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=_COORDINATOR_SYSTEM,
            tools=coordinator_tools,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")

        if resp.stop_reason == "tool_use":
            results = []
            for b in resp.content:
                if b.type == "tool_use":
                    result = _dispatch_sub_coordinator(b.name, b.input)
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": result,
                    })
            messages.append({"role": "user", "content": results})


_COORDINATOR_SYSTEM = (
    "You are a coordinator. For requests requiring order lookups or "
    "calculations, delegate to the sub-coordinator tool. "
    "For simple conversational questions answer directly without delegating."
)


def coordinator_agent_stream(user_message: str) -> str:
    messages = [{"role": "user", "content": user_message}]
    while True:
        with client.messages.stream(
            model=MODEL,
            max_tokens=4096,
            system=_COORDINATOR_SYSTEM,
            tools=coordinator_tools,
            messages=messages,
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta" and event.delta.type == "text_delta":
                    print(json.dumps({"type": "text_delta", "text": event.delta.text}), flush=True)
            final = stream.get_final_message()

        messages.append({"role": "assistant", "content": final.content})

        if final.stop_reason == "end_turn":
            answer = next(b.text for b in final.content if b.type == "text")
            print(json.dumps({"type": "done", "answer": answer}), flush=True)
            return answer

        if final.stop_reason == "tool_use":
            results = []
            for b in final.content:
                if b.type == "tool_use":
                    print(json.dumps({"type": "delegation", "tool": b.name, "input": b.input}), flush=True)
                    result = _dispatch_sub_coordinator(b.name, b.input)
                    print(json.dumps({"type": "delegation_result", "tool": b.name, "result": result[:300]}), flush=True)
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": result})
            messages.append({"role": "user", "content": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-agent hierarchy demo")
    parser.add_argument("--format", choices=["text", "json", "stream-json"], default="text", dest="fmt")
    args = parser.parse_args()

    query = (
        "What's the status of order 12345? "
        "Also, what is the total amount to be paid if the item costs 250 and shipping is 35? "
        "Get details for product SKU-002, look up customer CUST-001, "
        "and check the status of return RET-002."
    )

    if args.fmt == "stream-json":
        _quiet = True
        print(json.dumps({"type": "query", "text": query}), flush=True)
        coordinator_agent_stream(query)
    elif args.fmt == "json":
        _quiet = True
        answer = coordinator_agent(query)
        print(json.dumps({"query": query, "answer": answer}, indent=2))
    else:
        print(f"User: {query}\n")
        answer = coordinator_agent(query)
        print(f"\nAssistant: {answer}")
