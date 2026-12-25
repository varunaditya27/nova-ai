"""Ollama client — wraps the official `ollama` SDK (synchronous)."""
from __future__ import annotations

import ollama

from infra.llm.base_client import LLMClient


class OllamaClient(LLMClient):
    def __init__(self, model: str, base_url: str, *,
                 temperature: float | None = None, max_tokens: int | None = None,
                 timeout: float | None = None, context_tokens: int | None = None):
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._context_tokens = context_tokens
        self._client = ollama.Client(host=base_url, timeout=timeout)

    def _options(self, temperature, max_tokens) -> dict:
        options = {
            "temperature": self._temperature if temperature is None else temperature,
            "num_predict": self._max_tokens if max_tokens is None else max_tokens,
            # Ollama silently drops the start of a prompt that outgrows its default window, and the
            # start is where Nova's instructions are. Ask for the window the prompts are built for.
            "num_ctx": self._context_tokens,
        }
        return {k: v for k, v in options.items() if v is not None}

    def complete(self, prompt, *, system=None, history=None, temperature=None, max_tokens=None,
                 json_mode=False) -> str:
        extra = {"format": "json"} if json_mode else {}
        resp = self._client.chat(
            model=self._model, messages=self._messages(prompt, system, history), think=False,
            options=self._options(temperature, max_tokens), **extra)
        return resp["message"]["content"]

    def trouble(self) -> str | None:
        try:
            pulled = {m.model for m in self._client.list().models}
        except Exception:                  # refused, timed out, not Ollama: the user's answer is the same
            return "unreachable"
        return None if {self._model, f"{self._model}:latest"} & pulled else "missing"

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._client.embeddings(model=self._model, prompt=t)["embedding"] for t in texts]
