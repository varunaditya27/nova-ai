"""The two model roles, built from config: ``system1`` (quick replies and reading) and ``system2`` (writing),
plus ``embed``. All local Ollama; which model backs a role is a config/env knob (config/defaults.yaml)."""
from __future__ import annotations

from infra.llm.base_client import LLMClient
from infra.llm.ollama_client import OllamaClient

__all__ = ["LLMClient", "OllamaClient", "build_llm_clients"]

_ROLES = {"system1": "system1", "system2": "system2", "embed": "embeddings"}


def _build(role: dict, server: dict) -> LLMClient:
    return OllamaClient(model=role["model"], base_url=server["base_url"], temperature=role.get("temperature"),
                        max_tokens=role.get("max_tokens"), timeout=server.get("timeout_seconds"),
                        context_tokens=server.get("context_tokens"))


def build_llm_clients(config: dict) -> dict:
    llm = config["llm"]
    return {name: _build(llm[section], llm["providers"]["ollama"]) for name, section in _ROLES.items()}
