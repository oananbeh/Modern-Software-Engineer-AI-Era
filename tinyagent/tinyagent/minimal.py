"""The bare agent loop of Section 2.1.1. Superseded by loop.run (Section 2.1.3)."""
from .tools import TOOLS, run_tool


def run_minimal(task, client, model):
    history = [{"role": "user", "content": task}]
    while True:
        response = client.messages.create(model=model, max_tokens=8192,
                                          tools=TOOLS, messages=history)
        history.append({"role": "assistant", "content": response.content})
        calls = [b for b in response.content if b.type == "tool_use"]
        if not calls:
            return history
        history.append({"role": "user", "content": [run_tool(c) for c in calls]})
