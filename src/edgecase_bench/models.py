"""Model adapters. Each turns a prompt into a reply string.

Model specs are ``<provider>:<model>``:

* ``claude-cli:<model>``  uses the local Claude Code CLI (``claude -p``) with no tools,
  from an empty temporary directory, so the model cannot see the hidden tests.
  No API key needed; uses whatever account the CLI is signed in to.
* ``anthropic:<model>``   Anthropic Messages API, key in ``ANTHROPIC_API_KEY``.
* ``openai:<model>``      any OpenAI-compatible chat completions API, key in
  ``OPENAI_API_KEY``, base URL in ``OPENAI_BASE_URL`` (default api.openai.com).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

SYSTEM_PROMPT = (
    "You are an expert programmer. You will be given a precise specification. "
    "Read it carefully, including every edge case it states, and write a correct, efficient solution. "
    "Reply with the complete solution file in a single fenced code block."
)


class ModelError(RuntimeError):
    pass


@dataclass
class Reply:
    text: str
    seconds: float


class Model:
    spec: str

    def complete(self, prompt: str) -> Reply:  # pragma: no cover - interface
        raise NotImplementedError


class ClaudeCLI(Model):
    def __init__(self, model: str, timeout: float = 900):
        exe = shutil.which("claude")
        if not exe:
            raise ModelError("the `claude` CLI is not on PATH")
        self.exe = exe
        self.model = model
        self.timeout = timeout
        self.spec = f"claude-cli:{model}"

    def complete(self, prompt: str) -> Reply:
        cmd = [
            self.exe, "-p",
            "--model", self.model,
            "--output-format", "json",
            "--tools", "",
            "--no-session-persistence",
            "--system-prompt", SYSTEM_PROMPT,
        ]
        start = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="ecb-model-") as empty:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", cwd=empty, timeout=self.timeout)
        seconds = time.monotonic() - start
        if proc.returncode != 0:
            raise ModelError(f"claude CLI exited {proc.returncode}: {(proc.stderr or proc.stdout)[-1500:]}")
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise ModelError(f"claude CLI returned non-JSON output: {proc.stdout[:500]}") from exc
        if data.get("is_error"):
            raise ModelError(f"claude CLI error: {data.get('result')}")
        return Reply(data.get("result", ""), seconds)


def _post_json(url: str, headers: dict, body: dict, timeout: float = 600, retries: int = 4) -> dict:
    payload = json.dumps(body).encode()
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=payload, headers={"content-type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 529) and attempt < retries:
                time.sleep(2 ** attempt * 5)
                continue
            raise ModelError(f"HTTP {exc.code} from {url}: {exc.read()[:800]!r}") from exc
        except urllib.error.URLError as exc:
            if attempt < retries:
                time.sleep(2 ** attempt * 5)
                continue
            raise ModelError(f"request to {url} failed: {exc}") from exc
    raise ModelError("unreachable")


class AnthropicAPI(Model):
    def __init__(self, model: str, max_tokens: int = 16000):
        self.key = os.environ.get("ANTHROPIC_API_KEY")
        if not self.key:
            raise ModelError("ANTHROPIC_API_KEY is not set")
        self.model = model
        self.max_tokens = max_tokens
        self.spec = f"anthropic:{model}"

    def complete(self, prompt: str) -> Reply:
        start = time.monotonic()
        data = _post_json(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": self.key, "anthropic-version": "2023-06-01"},
            {"model": self.model, "max_tokens": self.max_tokens, "system": SYSTEM_PROMPT,
             "messages": [{"role": "user", "content": prompt}]},
        )
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        return Reply(text, time.monotonic() - start)


class OpenAICompatible(Model):
    def __init__(self, model: str):
        self.key = os.environ.get("OPENAI_API_KEY")
        if not self.key:
            raise ModelError("OPENAI_API_KEY is not set")
        self.base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.model = model
        self.spec = f"openai:{model}"

    def complete(self, prompt: str) -> Reply:
        start = time.monotonic()
        data = _post_json(
            f"{self.base}/chat/completions",
            {"authorization": f"Bearer {self.key}"},
            {"model": self.model, "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ]},
        )
        return Reply(data["choices"][0]["message"].get("content") or "", time.monotonic() - start)


PROVIDERS = {"claude-cli": ClaudeCLI, "anthropic": AnthropicAPI, "openai": OpenAICompatible}


def make_model(spec: str) -> Model:
    provider, sep, name = spec.partition(":")
    if not sep or not name or provider not in PROVIDERS:
        raise ModelError(f"bad model spec {spec!r}; expected one of {', '.join(PROVIDERS)} followed by ':<model>'")
    return PROVIDERS[provider](name)
