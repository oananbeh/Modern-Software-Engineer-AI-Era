"""tinyagent loop and tools against a scripted model (Sections 2.1 and 2.2)."""
import pytest

from fakes import APIError, FakeClient, response, text, tool_use
from tinyagent import tools
from tinyagent.loop import Limits, run


@pytest.fixture(autouse=True)
def repo(tmp_path, monkeypatch):
    (tmp_path / "price.py").write_text("def total(cents, qty):\n    return cents * qty + 1\n")
    (tmp_path / "test_price.py").write_text(
        "from price import total\n\ndef test_total():\n    assert total(250, 4) == 1000\n")
    monkeypatch.setattr(tools, "ROOT", tmp_path)
    return tmp_path


def test_fix_a_bug_in_four_turns(repo):
    client = FakeClient([
        response(tool_use("t1", "run_shell", command="python -m pytest -q")),
        response(tool_use("t2", "read_file", path="price.py")),
        response(tool_use("t3", "edit_file", path="price.py",
                          old_str="cents * qty + 1", new_str="cents * qty")),
        response(tool_use("t4", "run_shell", command="python -m pytest -q")),
        response(text("Removed the stray + 1 in total(); the test passes.")),
    ])
    r = run("Make the tests pass.", client, "fake-model")
    assert (r.stop, r.turns) == ("end_turn", 5)
    first, last = r.history[2]["content"][0], r.history[8]["content"][0]
    assert first["content"].startswith("exit code 1") and last["content"].startswith("exit code 0")
    assert "return cents * qty\n" in (repo / "price.py").read_text()


def test_context_grows_every_turn(repo):
    client = FakeClient([response(tool_use(f"t{i}", "read_file", path="price.py")) for i in range(2)]
                        + [response(tool_use("t9", "read_file", path="test_price.py"))])
    run("Read the code.", client, "fake-model")
    sizes = [len(req["messages"]) for req in client.requests]
    assert sizes == [1, 3, 5, 7]


def test_max_turns_stops_a_model_that_never_finishes(repo):
    client = FakeClient([response(tool_use(f"t{i}", "run_shell", command=f"echo {i}"))
                         for i in range(100)])
    r = run("Keep going.", client, "fake-model", Limits(max_turns=10))
    assert (r.stop, r.turns) == ("max_turns", 10)


def test_repeated_failing_edit_is_detected(repo):
    bad = dict(path="price.py", old_str="cents*qty+1", new_str="cents*qty")
    client = FakeClient([response(tool_use(f"t{i}", "edit_file", **bad)) for i in range(100)])
    r = run("Fix it.", client, "fake-model")
    assert (r.stop, r.turns) == ("repeated_call", 3)
    assert r.history[-1]["content"][0]["is_error"] is True


def test_token_budget(repo):
    client = FakeClient([response(tool_use(f"t{i}", "read_file", path="test_price.py"))
                         for i in range(100)])
    r = run("Read.", client, "fake-model", Limits(max_tokens_total=600, max_repeats=99))
    assert r.stop == "token_budget" and r.tokens >= 600


def test_transient_errors_are_retried_with_backoff(repo):
    waits = []
    client = FakeClient([response(text("ok"))], failures=[APIError(529), APIError(429)])
    r = run("Hi.", client, "fake-model", sleep=waits.append)
    assert (r.stop, waits) == ("end_turn", [1, 2])


def test_client_errors_are_not_retried(repo):
    client = FakeClient([], failures=[APIError(400)])
    with pytest.raises(APIError):
        run("Hi.", client, "fake-model", sleep=lambda s: None)


def test_max_tokens_stop_is_reported(repo):
    client = FakeClient([response(text("partial"), stop="max_tokens")])
    assert run("Hi.", client, "fake-model").stop == "max_tokens"


def test_minimal_loop_runs_until_the_model_stops_calling_tools(repo):
    from tinyagent.minimal import run_minimal
    client = FakeClient([response(tool_use("t1", "read_file", path="price.py")),
                         response(text("total() adds one cent too many."))])
    history = run_minimal("Review price.py.", client, "fake-model")
    assert len(history) == 4 and history[2]["content"][0]["tool_use_id"] == "t1"
