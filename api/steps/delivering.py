"""Layers 11 SC-1 and 9 on the live path: the last look, and how it lands."""
from __future__ import annotations

import logging

from backend.layer8_tools import NOT_KEPT, false_promise
from backend.layer9_output import format_reply
from backend.layer11_safety import asks_if_loved, last_look, says_they_love
from infra.db.format_profile_store import PostgresFormatProfileStore

logger = logging.getLogger("nova.api")


def guardrails(ctx, text: str) -> str:
    reply, why = last_look(
        text, may_say_love=not ctx.crisis_active and (asks_if_loved(ctx.message) or says_they_love(ctx.message)))
    if why:
        logger.info("took out of a reply: %s", ", ".join(why))
    # A tool turn says what it saved; a model reply has saved nothing.
    return NOT_KEPT if not ctx.tool_invoked and false_promise(ctx.message, reply) else reply


def deliver(app, ctx, text: str) -> str:
    profile = PostgresFormatProfileStore(app.session_factory, ctx.user_id).load()
    return format_reply(text, "crisis" if ctx.crisis_active else ctx.conversation_mode, profile)
