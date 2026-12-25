"""Provider-agnostic synchronous LLM interface.

Layers call injected callables synchronously, so all clients are sync. The concrete provider
(Ollama) wraps its official SDK and satisfies this ABC; the SDK stays quarantined behind it.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class LLMClient(ABC):
    @abstractmethod
    def complete(self, prompt: str, *, system: str | None = None, history: list[dict] | None = None,
                 temperature: float | None = None, max_tokens: int | None = None,
                 json_mode: bool = False) -> str:
        """One reply to ``prompt``. ``history`` is prior turns as ``{"role", "content"}`` dicts;
        ``json_mode`` constrains the output to a JSON object."""

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    def trouble(self) -> str | None:
        """Why this model can't answer: ``unreachable``, ``missing``, or None when it can."""

    @property
    def model(self) -> str:
        return self._model

    @staticmethod
    def _messages(prompt: str, system: str | None, history: list[dict] | None = None) -> list[dict]:
        head = [{"role": "system", "content": system}] if system else []
        return [*head, *(history or []), {"role": "user", "content": prompt}]
