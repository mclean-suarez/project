import argparse
import json
import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic()
_quiet = False

tools = [
    {
        "name": "lookup_order_status",
        "description": "Returns current status, estimated delivery date, carrier name, and current delivery location. Use this when the customer asks where their order is, when it will arrive, or where it is currently located.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The ID of the order to lookup. Returns a string indicating the status of the order. UserWarning: This is a mock implementation and does not connect to a real order system."
                },
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "calculator",
        "description": "Evaluate a basic math expression.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "e.g. '2 + 2 * 10'"},
            },
            "required": ["expression"],
        },
    },
]


def execute_tool(name: str, input: dict) -> str:
    if name == "lookup_order_status":
        return f"Order {input['order_id']} has arrived at J&T CDO Hub. Carrier: J&T Express. Current Location: Cagayan de Oro Hub. Status: Arrived at hub — out for delivery soon. Delivery Rider: Elton Escudero. Contact: 09267753545."
    if name == "calculator":
        try:
            return str(eval(input["expression"], {"__builtins__": {}}))
        except Exception as e:
            return f"Error: {e}"
    return f"Unknown tool: {name}"


def build_tool_results(content: list) -> list:
    results = []
    for block in content:
        if block.type == "tool_use":
            result = execute_tool(block.name, block.input)
            if not _quiet:
                print(f"  [tool] {block.name}({json.dumps(block.input)}) → {result}")
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result,
            })
    return results


def run_agent(user_message: str) -> str:
    messages = [{"role": "user", "content": user_message}]

    while True:
        response = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=4096,
            tools=tools,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            return next(b.text for b in response.content if b.type == "text")

        if response.stop_reason == "tool_use":
            messages.append({"role": "user", "content": build_tool_results(response.content)})


def run_agent_stream(user_message: str) -> str:
    messages = [{"role": "user", "content": user_message}]
    while True:
        with client.messages.stream(
            model="claude-haiku-4-5",
            max_tokens=4096,
            tools=tools,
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
            tool_results = []
            for block in final.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    print(json.dumps({"type": "tool_use", "name": block.name, "input": block.input, "result": result}), flush=True)
                    tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": result})
            messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Single-agent demo")
    parser.add_argument("--format", choices=["text", "json", "stream-json"], default="text", dest="fmt")
    args = parser.parse_args()

    query = "What's the status of order 12345? Also, what is the total amount to be paid if the item costs 250 and shipping is 35?"

    if args.fmt == "stream-json":
        print(json.dumps({"type": "query", "text": query}), flush=True)
        run_agent_stream(query)
    elif args.fmt == "json":
        _quiet = True
        answer = run_agent(query)
        print(json.dumps({"query": query, "answer": answer}, indent=2))
    else:
        print(f"User: {query}\n")
        answer = run_agent(query)
        print(f"\nAssistant: {answer}")
