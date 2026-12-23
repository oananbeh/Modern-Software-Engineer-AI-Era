"""A scripted stand-in for the Anthropic client, shaped like Messages API responses."""
import json
from types import SimpleNamespace as NS


def text(t):
    return NS(type="text", text=t)


def tool_use(id, name, **input):
    return NS(type="tool_use", id=id, name=name, input=input)


def response(*blocks, stop=None):
    stop = stop or ("tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn")
    return NS(content=list(blocks), stop_reason=stop, usage=None)


def _chars(messages):
    return len(json.dumps(messages, default=lambda o: vars(o)))


class FakeClient:
    """Replays scripted responses; usage approximates 4 characters per token."""

    def __init__(self, script, failures=()):
        self.script, self.failures, self.requests = list(script), list(failures), []
        self.messages = self

    def create(self, **kwargs):
        if self.failures:
            raise self.failures.pop(0)
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        reply = self.script.pop(0) if self.script else response(text("done"))
        reply.usage = NS(input_tokens=_chars(kwargs["messages"]) // 4,
                         output_tokens=_chars(reply.content) // 4)
        return reply


class APIError(Exception):
    def __init__(self, status_code):
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code
