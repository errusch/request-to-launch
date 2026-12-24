"""Asks Claude one question and gets back JSON in a fixed shape.

Two ways to run the same job: the signed-in ``claude`` command on this computer, or the Claude API.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

MODEL = "claude-opus-5-6"
TRIES = 3
PAUSE = 5.0  # seconds before the second try, doubled after that
TIME_LIMIT = 1500  # seconds for one job
REASON = 200  # letters of an error to pass on
MAX_OUTPUT = 128_000  # matching three long documents can take more than 90,000
PRICE_IN, PRICE_OUT = 4 / 1_000_000, 20 / 1_000_000  # dollars per token, for the cost line in the run record
OWN_SESSION = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")  # set when a Claude Code session starts this tool

# How hard Claude should think about each job.
EFFORT = {
    "ground_rules": "medium", "read_request": "medium", "read_proposal": "medium", "read_contract": "medium",
    "compare": "medium", "group_rows": "medium", "order_work": "medium", "find_problems": "high", "skeptic": "high",
    "ask_facts": "high",
}


class EngineError(Exception):
    """Claude gave no usable answer."""


@dataclass(frozen=True)
class Answer:
    data: dict[str, Any]
    seconds: float
    cost: float
    tokens_in: int = 0
    tokens_out: int = 0


class Engine(Protocol):
    name: str

    def ask(self, job: str, system: str, prompt: str, schema: dict[str, Any], pictures: Sequence[bytes] = ()) -> Answer: ...


def _content(prompt: str, pictures: Sequence[bytes]) -> str | list[dict[str, Any]]:
    """The question, with its numbered pictures in front."""
    if not pictures:
        return prompt
    shown: list[dict[str, Any]] = []
    for number, picture in enumerate(pictures, 1):
        data = base64.b64encode(picture).decode()
        shown += [{"type": "text", "text": f"Picture {number}"},
                  {"type": "image", "source": {"type": "base64", "media_type": "image/webp", "data": data}}]
    return [*shown, {"type": "text", "text": prompt}]


class NotInstalled(EngineError):
    """Something this computer needs first. Trying again cannot help."""


def _try_again(job: str, attempt: Callable[[], Answer], wait: Callable[[float], None]) -> Answer:
    reason = ""
    for turn in range(TRIES):
        try:
            return attempt()
        except NotInstalled:
            raise
        except EngineError as error:
            reason = str(error)
            if turn < TRIES - 1:
                wait(PAUSE * 2**turn)
    raise EngineError(f"{job} failed {TRIES} times. Last reason: {reason}")


def _tokens(usage: dict[str, Any]) -> tuple[int, int]:
    read = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    return sum(int(usage.get(key) or 0) for key in read), int(usage.get("output_tokens") or 0)


@dataclass(frozen=True)
class ClaudeCommand:
    """Runs the ``claude`` command with every tool switched off, so it can only read and answer."""

    model: str = MODEL
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run
    wait: Callable[[float], None] = time.sleep
    name: str = "claude command"

    def ask(self, job: str, system: str, prompt: str, schema: dict[str, Any], pictures: Sequence[bytes] = ()) -> Answer:
        return _try_again(job, lambda: self._once(job, system, prompt, schema, pictures), self.wait)

    def _command(self, job: str, system: str, schema: dict[str, Any], with_pictures: bool) -> list[str]:
        words = ["Follow the job at the end of the text you were given.", "--output-format", "json"]
        blocks = ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
        return [
            "claude", "-p", *(blocks if with_pictures else words),
            "--system-prompt", system, "--model", self.model, "--effort", EFFORT.get(job, "medium"),
            "--tools", "", "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config",
            "--disable-slash-commands", "--json-schema", json.dumps(schema),
        ]

    def _once(self, job: str, system: str, prompt: str, schema: dict[str, Any], pictures: Sequence[bytes]) -> Answer:
        env = {key: value for key, value in os.environ.items() if key not in OWN_SESSION}
        message = {"type": "user", "message": {"role": "user", "content": _content(prompt, pictures)}}
        try:
            done = self.run(
                self._command(job, system, schema, bool(pictures)), input=json.dumps(message) + "\n" if pictures else prompt,
                env=env, text=True, capture_output=True, timeout=TIME_LIMIT, check=False,
            )
        except FileNotFoundError as error:
            raise NotInstalled("Claude Code is not installed on this computer. Get it at https://claude.com/claude-code, "
                               "or use the Claude API: add --engine api") from error
        except subprocess.TimeoutExpired as error:
            raise EngineError(f"no answer after {TIME_LIMIT} seconds") from error
        return _read_command(done)


def _read_command(done: subprocess.CompletedProcess) -> Answer:
    last = done.stdout.strip().rpartition("\n")[2]  # with pictures the command prints its steps first, one on each line
    try:
        reply = json.loads(last)
    except json.JSONDecodeError as error:
        raise EngineError(f"the answer could not be read (exit code {done.returncode})") from error
    data = reply.get("structured_output")
    if reply.get("is_error") or not isinstance(data, dict):
        said = str(reply.get("result") or "").strip().partition("\n")[0][:REASON]
        raise EngineError(f"the claude command said: {said}" if said else "the claude command gave no answer and no reason")
    tokens_in, tokens_out = _tokens(reply.get("usage") or {})
    return Answer(data, reply.get("duration_ms", 0) / 1000, reply.get("total_cost_usd") or 0.0, tokens_in, tokens_out)


STOPPED = {
    "schema_enforcement_failed": "the answer did not fit the expected shape",
    "refusal": "Claude declined the request",
    "max_tokens": "the answer was cut off",
}


def _api_client() -> Any:
    try:
        import anthropic
    except ImportError as error:
        raise NotInstalled("The Claude API needs one more package. Start the tool like this: "
                           "uv run --extra api launch read <folder> --engine api") from error
    return anthropic.Anthropic(max_retries=4, timeout=TIME_LIMIT)


@dataclass(frozen=True)
class ClaudeApi:
    """Calls the Claude API. Needs ``ant auth login`` or ANTHROPIC_API_KEY."""

    client: Any = field(default_factory=_api_client)
    model: str = MODEL
    wait: Callable[[float], None] = time.sleep
    name: str = "Claude API"

    def ask(self, job: str, system: str, prompt: str, schema: dict[str, Any], pictures: Sequence[bytes] = ()) -> Answer:
        return _try_again(job, lambda: self._once(job, system, prompt, schema, pictures), self.wait)

    def _once(self, job: str, system: str, prompt: str, schema: dict[str, Any], pictures: Sequence[bytes]) -> Answer:
        started = time.monotonic()
        request = {
            "model": self.model,
            "max_tokens": MAX_OUTPUT,
            "system": system,
            "messages": [{"role": "user", "content": _content(prompt, pictures)}],
            "output_config": {"effort": EFFORT.get(job, "medium"), "format": {"type": "json_schema", "schema": schema}},
            "betas": ["server-side-fallback-2026-07-01"],
            "fallbacks": "default",
        }
        with self.client.beta.messages.stream(**request) as stream:
            message = stream.get_final_message()
        if message.stop_reason in STOPPED:
            raise EngineError(STOPPED[message.stop_reason])
        text = "".join(block.text for block in message.content if block.type == "text")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise EngineError("the answer was not valid JSON") from error
        tokens_in, tokens_out = message.usage.input_tokens, message.usage.output_tokens
        cost = tokens_in * PRICE_IN + tokens_out * PRICE_OUT
        return Answer(data, time.monotonic() - started, cost, tokens_in, tokens_out)


def pick(name: str) -> Engine:
    """``command`` runs on this computer's Claude sign-in, ``api`` on an API account."""
    if name == "command":
        return ClaudeCommand()
    if name == "api":
        return ClaudeApi()
    raise EngineError(f"{name!r} is not an engine. Use command or api")
