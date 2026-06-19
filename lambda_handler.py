import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import agent as _agent_module
import multi_agent as _multi_module


def handler(event, context):
    """
    Expected event shape:
      {
        "query": "What's the status of order 12345?",
        "agent": "single" | "multi"   (default: "single")
      }
    Send {"type": "health"} for a no-cost liveness probe.
    """
    if event.get("type") == "health":
        return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"status": "ok"})}

    query = event.get("query", "")
    if not query:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "query is required"}),
        }

    _agent_module._quiet = True
    _multi_module._quiet = True

    if event.get("agent") == "multi":
        answer = _multi_module.coordinator_agent(query)
    else:
        answer = _agent_module.run_agent(query)

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"query": query, "answer": answer}),
    }
