import json
import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic()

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


if __name__ == "__main__":
    query = "What's the status of order 12345? Also, what is the total amount to be paid if the item costs 250 and shipping is 35?"
    print(f"User: {query}\n")
    answer = run_agent(query)
    print(f"\nAssistant: {answer}")
