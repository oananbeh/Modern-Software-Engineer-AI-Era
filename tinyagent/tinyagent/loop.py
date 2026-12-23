"""The agent loop of tinyagent (Sections 2.1.1 to 2.1.3)."""
import json
import time
from collections import Counter
from dataclasses import dataclass, field

from .tools import TOOLS, run_tool

SYSTEM = ("You are tinyagent, a coding agent working in a Python repository. "
          "Use the tools to read and change files and to run tests. "
          "When the task is done, reply with a short summary and no tool call.")
RETRYABLE = {429, 500, 502, 503, 529}  # rate limited, server error, overloaded


@dataclass
class Limits:
    max_turns: int = 30            # model calls per run
    max_tokens_total: int = 500_000  # input + output tokens across the run
    max_repeats: int = 3           # same call with the same result
    max_retries: int = 4           # per model call, for transient API errors


@dataclass
class Run:
    stop: str = ""
    turns: int = 0
    tokens: int = 0
    final_text: str = ""
    history: list = field(default_factory=list)


def call_model(client, model, history, tools, limits, sleep=time.sleep, system=SYSTEM):
    for attempt in range(limits.max_retries + 1):
        try:
            return client.messages.create(model=model, max_tokens=8192, system=system,
                                          tools=tools, messages=history)
        except Exception as exc:
            if getattr(exc, "status_code", None) not in RETRYABLE \
                    or attempt == limits.max_retries:
                raise
            sleep(min(2 ** attempt, 30))  # 1, 2, 4, 8 seconds


def run(task, client, model, limits=Limits(), tools=TOOLS, execute=run_tool, sleep=time.sleep,
        system=SYSTEM):  # system: added in Section 4.3.2 so a subagent role can carry its own prompt
    r = Run(history=[{"role": "user", "content": task}])
    seen = Counter()
    while True:
        if r.turns >= limits.max_turns:
            r.stop = "max_turns"
            return r
        if r.tokens >= limits.max_tokens_total:
            r.stop = "token_budget"
            return r
        response = call_model(client, model, r.history, tools, limits, sleep, system)
        r.turns += 1
        r.tokens += response.usage.input_tokens + response.usage.output_tokens
        r.history.append({"role": "assistant", "content": response.content})
        if response.stop_reason != "tool_use":  # end_turn, max_tokens, refusal, ...
            r.stop = response.stop_reason
            r.final_text = "".join(b.text for b in response.content if b.type == "text")
            return r
        results = []
        for call in (b for b in response.content if b.type == "tool_use"):
            result = execute(call)
            results.append(result)
            seen[call.name, json.dumps(call.input, sort_keys=True), str(result["content"])] += 1
        r.history.append({"role": "user", "content": results})
        if max(seen.values()) >= limits.max_repeats:
            r.stop = "repeated_call"
            return r
