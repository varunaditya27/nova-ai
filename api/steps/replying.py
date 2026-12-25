"""Layer 4 on the live path: gather everything this reply should know, then write it."""
from __future__ import annotations

import logging
from datetime import timedelta

from api.clock import as_utc
from api.looking_back import asks_to_remember
from api.steps.communication_style import communication_model
from api.steps.noticing import moment_lines
from api.transcript import recent_history
from backend.layer2_memory import current_situations, facts_for
from backend.layer4_persona import (
    PersonaPacket,
    ReplyBrief,
    calibrate_voice,
    compute_relationship_state,
    resolve_persona_state,
    write_reply,
)
from backend.layer4_persona.style_learning import persona_style_directive
from infra.db.format_profile_store import PostgresFormatProfileStore
from infra.db.message_search import telling_words

logger = logging.getLogger("nova.api")

_STILL_TALKING = timedelta(hours=1)
_SELF_BELIEFS = 3
_PEOPLE = 6
_ONGOING = 5
_HARD = -0.4                       # valence at which a message is plainly bad news
_NOTES = 6                         # about somebody they are talking about right now
_FAMILIARITY = {
    "new": "You've only just met. Be warm, but don't act like old friends.",
    "acquaintance": "You've talked a few times and are still getting to know each other.",
    "developing": "You know each other well enough to tease a little and pick up old topics.",
    "established": "You know each other well. Be direct, and notice patterns out loud when it helps.",
    "close": "You go back a long way. You can say the thing others wouldn't.",
}


def display_name(app) -> str:
    uwm = app.memories.load_uwm(app.default_user_id)
    return (uwm.profile.preferred_name if uwm else None) or ""


def _self_beliefs(app) -> list:
    """Nova's strongest beliefs about herself. The immutable ones are safety policy, enforced by
    Layer 11 rather than by reminding the model."""
    beliefs = [b for b in app.memories.identity_beliefs() if not b.is_immutable]
    return sorted(beliefs, key=lambda b: b.centrality, reverse=True)[:_SELF_BELIEFS]


def _persona(app, ctx, uwm) -> PersonaPacket:
    relationship = compute_relationship_state(persisted=app.relationship.load())
    state = resolve_persona_state(
        identity_memory_entries=_self_beliefs(app),
        psychological_model=uwm.psychological_model if uwm else None,
        communication_model=communication_model(app),
        session_context={"conversation_mode": ctx.conversation_mode})
    voice = calibrate_voice(
        conversation_mode=ctx.conversation_mode, circadian_band=app.clock.band(ctx.now),
        relationship_state=relationship, persona_state=state,
        background_state=ctx.emotion_intent.background_state)
    return PersonaPacket(persona_state=state, relationship_state=relationship, voice_parameters=voice)


def _people_lines(app, ctx) -> list[str]:
    graph = app.people.load_graph(ctx.user_id)
    if graph is None:
        return []
    said = ctx.message.lower()
    people = sorted(graph.nodes.values(), reverse=True, key=lambda n: (
        any(a.lower() in said for a in [n.display_name, *n.name_aliases] if a), n.mention_count))
    lines = []
    for node in people[:_PEOPLE]:
        relation = node.relationship_subtype or node.relationship_type.replace("_", " ")
        about = "" if relation == "unknown" else f" ({relation})"
        named = any(a.lower() in said for a in [node.display_name, *node.name_aliases] if a)
        notes = "; ".join(n.text for n in node.notes[-_NOTES if named else -1:])
        lines.append(f"{node.display_name}{about}" + (f": {notes}" if notes else ""))
    return lines


def _last_spoke(app, ctx) -> str:
    last = as_utc(app.messages.last_from("user"))
    return "" if last is None or ctx.now - last < _STILL_TALKING else app.clock.ago(last, ctx.now)


def _log(app, ctx) -> tuple[list[str], str]:
    """The last few sittings, oldest first, and the part of this one that has slid out of view."""
    now = app.sittings.get(ctx.session_id)
    past = app.sittings.noted(but=ctx.session_id)
    return [f"{app.clock.ago(s.ended, ctx.now)}: {s.note}" for s in reversed(past)], now.note if now else ""


def build_brief(app, ctx) -> ReplyBrief:
    uwm = app.memories.load_uwm(ctx.user_id)
    ctx.persona = _persona(app, ctx, uwm)
    relationship, voice = ctx.persona.relationship_state, ctx.persona.voice_parameters
    facts = facts_for(app.memories.active_semantic(ctx.user_id), app.embedder.embed(ctx.message))
    known = [f.statement for f in facts]
    if uwm and uwm.psychological_model.preferred_support_style:
        known.append(f"What helps them: {uwm.psychological_model.preferred_support_style}")
    if uwm:
        known += [f"Avoid: {t.description}" for t in uwm.psychological_model.known_triggers[-4:]]
    last_times, earlier = _log(app, ctx)
    asked = PostgresFormatProfileStore(app.session_factory, ctx.user_id).load().asked_length
    return ReplyBrief(
        name=display_name(app), now=app.clock.in_words(ctx.now), last_spoke=_last_spoke(app, ctx),
        familiarity=" ".join(p for p in (_FAMILIARITY.get(relationship.stage, ""),
                                         persona_style_directive(relationship)) if p),
        facts=known, people=_people_lines(app, ctx),
        ongoing=[s.description for s in current_situations(uwm, ctx.now)[:_ONGOING]],
        memories=[f"{s.fuzzy_temporal_label}: {s.memory.summary}" for s in ctx.recalled_memories],
        bad_news=ctx.emotion_intent.primary_emotion.valence <= _HARD, remembering=asks_to_remember(ctx.message),
        looking_back=ctx.looking_back, last_times=last_times, earlier=earlier,
        nova_self=[b.statement for b in _self_beliefs(app)],
        moment=moment_lines(app, ctx), asked_length=asked,
        max_chars=voice.max_response_length_chars + (400 if asked == "long" else 0))


def _unknown(brief: ReplyBrief, message: str, history: list) -> str:
    """The words of a question about the past that nothing Nova holds mentions. A 7B model asked "what did I tell you about
    my cat?" with no cat anywhere will describe the cat; no instruction in the abstract stops it, a plain fact does."""
    if not brief.remembering:
        return ""
    held = " ".join([brief.name, *brief.facts, *brief.people, *brief.ongoing, *brief.memories, *brief.looking_back,
                     *brief.last_times, brief.earlier, *(turn["content"] for turn in history)]).lower()
    words = telling_words(message)
    if not words or brief.memories or any(word in held for word in words):
        return ""
    return ", ".join(words)


def respond(app, ctx) -> str:
    def chat(system: str, history: list, message: str) -> str:
        return app.llm_clients["system2"].complete(message, system=system, history=history)

    brief, history = build_brief(app, ctx), recent_history(app, ctx)
    brief.unknown = _unknown(brief, ctx.message, history)
    return write_reply(ctx.message, brief, history, chat)
