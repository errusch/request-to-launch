import json
import subprocess
import sys

import pytest

from request_to_launch import engine

SCHEMA = {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"], "additionalProperties": False}


def reply(**changes):
    base = {
        "is_error": False, "subtype": "success", "structured_output": {"n": 7}, "total_cost_usd": 0.03,
        "duration_ms": 1900, "usage": {"input_tokens": 10, "output_tokens": 5}, "modelUsage": {"claude-opus-5-6": {}},
    }
    return json.dumps({**base, **changes})


def runner(*outputs):
    """Stands in for the claude command and records how it was called."""
    calls, left = [], list(outputs)

    def run(command, **options):
        calls.append((command, options))
        code, text = left.pop(0)
        return subprocess.CompletedProcess(command, code, stdout=text, stderr="")

    return run, calls


def test_the_answer_and_its_cost_come_back():
    run, calls = runner((0, reply()))
    answer = engine.ClaudeCommand(run=run).ask("ground_rules", "Be exact.", "Read this.", SCHEMA)
    assert answer.data == {"n": 7}
    assert answer.seconds == pytest.approx(1.9)
    assert answer.cost == pytest.approx(0.03)
    command, options = calls[0]
    assert options["input"] == "Read this."
    assert "Read this." not in " ".join(command)
    assert command[command.index("--model") + 1] == engine.MODEL
    assert command[command.index("--tools") + 1] == ""


def test_a_failed_answer_is_tried_again():
    run, calls = runner((0, reply(is_error=True, subtype="error_max_structured_output_retries")), (0, reply()))
    assert engine.ClaudeCommand(run=run, wait=lambda _: None).ask("compare", "s", "p", SCHEMA).data == {"n": 7}
    assert len(calls) == 2


def test_it_gives_up_with_a_clear_error():
    run, _ = runner(*[(1, "")] * engine.TRIES)
    with pytest.raises(engine.EngineError, match="compare"):
        engine.ClaudeCommand(run=run, wait=lambda _: None).ask("compare", "s", "p", SCHEMA)


def test_the_reason_the_command_gives_is_passed_on():
    """A used-up plan is reported as an error with the subtype success, so the subtype alone says nothing."""
    words = "You've hit your limit. It resets at 1am.\nMore about limits"
    run, _ = runner(*[(1, reply(is_error=True, structured_output=None, result=words))] * engine.TRIES)
    with pytest.raises(engine.EngineError, match=r"the claude command said: You've hit your limit\. It resets at 1am\.$"):
        engine.ClaudeCommand(run=run, wait=lambda _: None).ask("compare", "s", "p", SCHEMA)


def test_text_that_is_not_json_is_an_error():
    run, _ = runner(*[(0, "hello")] * engine.TRIES)
    with pytest.raises(engine.EngineError, match="could not be read"):
        engine.ClaudeCommand(run=run, wait=lambda _: None).ask("compare", "s", "p", SCHEMA)


def test_a_missing_command_says_what_to_install():
    waits = []

    def run(*_args, **_options):
        raise FileNotFoundError("claude")

    with pytest.raises(engine.EngineError, match="^Claude Code is not installed on this computer. Get it at https"):
        engine.ClaudeCommand(run=run, wait=waits.append).ask("compare", "s", "p", SCHEMA)
    assert waits == []  # trying again cannot help


def test_a_missing_package_says_how_to_start_the_tool_with_it(monkeypatch):
    monkeypatch.setitem(sys.modules, "anthropic", None)
    with pytest.raises(engine.EngineError, match="uv run --extra api launch read <folder> --engine api"):
        engine.ClaudeApi()


def test_pictures_go_along_with_the_question():
    lines = "\n".join([json.dumps({"type": "system"}), json.dumps({"type": "assistant"}), reply(type="result")])
    run, calls = runner((0, lines + "\n"))
    answer = engine.ClaudeCommand(run=run).ask("read_pictures", "Copy.", "Copy the words.", SCHEMA, [b"one", b"two"])
    assert answer.data == {"n": 7}
    command, options = calls[0]
    assert command[command.index("--input-format") + 1] == "stream-json"
    content = json.loads(options["input"])["message"]["content"]
    assert [block["type"] for block in content] == ["text", "image", "text", "image", "text"]
    assert (content[0]["text"], content[-1]["text"]) == ("Picture 1", "Copy the words.")
    assert content[1]["source"] == {"type": "base64", "media_type": "image/webp", "data": "b25l"}


class FakeStream:
    def __init__(self, message):
        self.message = message

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def get_final_message(self):
        return self.message


class FakeMessage:
    def __init__(self, text='{"n": 7}', stop="end_turn"):
        self.stop_reason = stop
        self.content = [type("Block", (), {"type": "text", "text": text})()]
        self.usage = type("Usage", (), {"input_tokens": 100, "output_tokens": 20})()
        self.model = engine.MODEL


class FakeClient:
    def __init__(self, *messages):
        self.sent, left = [], list(messages)

        def stream(**request):
            self.sent.append(request)
            return FakeStream(left.pop(0))

        self.beta = type("Beta", (), {"messages": type("Messages", (), {"stream": staticmethod(stream)})()})()


def test_the_api_engine_sends_the_schema_and_reads_the_json():
    client = FakeClient(FakeMessage())
    answer = engine.ClaudeApi(client=client).ask("compare", "Be exact.", "Read this.", SCHEMA)
    assert answer.data == {"n": 7}
    sent = client.sent[0]
    assert sent["model"] == engine.MODEL
    assert sent["output_config"]["format"]["schema"] == SCHEMA
    assert answer.cost == pytest.approx((100 * 4 + 20 * 20) / 1_000_000)
    assert sent["messages"] == [{"role": "user", "content": "Read this."}]


def test_the_api_engine_sends_pictures_too():
    client = FakeClient(FakeMessage())
    engine.ClaudeApi(client=client).ask("read_pictures", "Copy.", "Copy the words.", SCHEMA, [b"one"])
    assert [block["type"] for block in client.sent[0]["messages"][0]["content"]] == ["text", "image", "text"]


def test_the_api_engine_retries_when_the_schema_was_not_met():
    client = FakeClient(FakeMessage(stop="schema_enforcement_failed"), FakeMessage())
    assert engine.ClaudeApi(client=client, wait=lambda _: None).ask("compare", "s", "p", SCHEMA).data == {"n": 7}


@pytest.mark.parametrize(("stop", "words"), [("refusal", "declined"), ("max_tokens", "cut off")])
def test_the_api_engine_explains_why_it_stopped(stop, words):
    client = FakeClient(*[FakeMessage(stop=stop) for _ in range(engine.TRIES)])
    with pytest.raises(engine.EngineError, match=words):
        engine.ClaudeApi(client=client, wait=lambda _: None).ask("compare", "s", "p", SCHEMA)
