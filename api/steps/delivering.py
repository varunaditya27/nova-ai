"""Layers 11 SC-1 and 9 on the live path: the last look, and how it lands."""
from __future__ import annotations

from backend.layer9_output import format_reply
from backend.layer11_safety import run_all_checks
from infra.db.format_profile_store import PostgresFormatProfileStore


def guardrails(_ctx, text: str) -> tuple[str, list[str]]:
    result = run_all_checks(text)
    return result.final_response or text, [v.check_name for v in result.violations]


def deliver(app, ctx, text: str) -> str:
    profile = PostgresFormatProfileStore(app.session_factory, ctx.user_id).load()
    return format_reply(text, "crisis" if ctx.crisis_active else ctx.conversation_mode, profile)
