"""Layer 4 on the live path: gather everything this reply should know, then write it."""

from __future__ import annotations

import logging
import re
from datetime import timedelta

from api.clock import as_utc
from api.looking_back import asks_to_remember
from api.steps.bearing import HARD
from api.steps.noticing import FELT, SOUNDS, moment_lines
from api.transcript import recent_history
from api.when import gone_by
from api.writers.links import about
from backend.layer2_memory import current_situations, facts_for, in_words
from backend.layer4_persona import ReplyBrief, how_they_talk, reply_length, write_reply
from backend.layer5_relationship import standing
from backend.layer7_goals import OPEN, by_relevance
from backend.layer7_goals import in_words as in_words_goal
from infra.db.format_profile_store import PostgresFormatProfileStore
from infra.db.message_search import telling_words

logger = logging.getLogger("nova.api")

_STILL_TALKING = timedelta(hours=1)
_SELF_BELIEFS = 3
_PEOPLE = 6
_LONG_KNOWN = timedelta(days=90)
_ONGOING = 5
_GOALS = 3
_AVOID = 4  # what upsets them, most often said first
_NOTES = 6  # about somebody they are talking about right now
_LATELY = 80  # messages, both sides, to read their manner off
_OPENED_UP = 3
_TRUSTED = "They have trusted you with hard things more than once. Honour that; never act surprised by it."
_FAMILIARITY = {
    "new": "You've only just met. Be warm, but don't act like old friends.",
    "acquaintance": "You've talked a few times and are still getting to know each other.",
    "developing": "You know each other well enough to tease a little and pick up old topics.",
    "established": "You know each other well. Be direct, and notice patterns out loud when it helps.",
    "close": "You go back a long way. You can say the thing others wouldn't.",
}


def _self_beliefs(app) -> list:
    """Nova's strongest beliefs about herself. The immutable ones are safety policy, enforced by
    Layer 11 rather than by reminding the model."""
    beliefs = [b for b in app.memories.identity_beliefs() if not b.is_immutable]
    return sorted(beliefs, key=lambda b: b.centrality, reverse=True)[:_SELF_BELIEFS]


def _familiarity(relationship, said: list[str]) -> str:
    trusted = _TRUSTED if relationship.vulnerability_moments >= _OPENED_UP else ""
    return " ".join(p for p in (_FAMILIARITY[relationship.stage], trusted, how_they_talk(relationship, said)) if p)


def _between(app, ctx, node) -> str:
    """How things stand between them and someone they are talking about right now."""
    stands = standing([e for e in app.people.recent_events(ctx.user_id) if e.person_id == node.person_id], ctx.now)
    parts = ["has been there for them more than once"] if stands.supports_them else []
    if stands.open_conflict is not None:
        parts.append(
            f"they fell out {app.clock.ago(stands.open_conflict.reported_timestamp, ctx.now)} "
            "and you haven't heard that it's settled"
        )
    if node.first_mentioned and ctx.now - node.first_mentioned >= _LONG_KNOWN:
        parts.append(f"you first heard of them {app.clock.ago(node.first_mentioned, ctx.now)}")
    return "; ".join(parts)


def _people_lines(app, ctx) -> list[str]:
    graph = app.people.load_graph(ctx.user_id)
    if graph is None:
        return []
    said = ctx.message.lower()
    people = sorted(
        graph.nodes.values(),
        reverse=True,
        key=lambda n: (any(a.lower() in said for a in [n.display_name, *n.name_aliases] if a), n.mention_count),
    )
    lines = []
    for node in people[:_PEOPLE]:
        relation = node.relationship_subtype or node.relationship_type.replace("_", " ")
        about = "" if relation == "unknown" else f" ({relation})"
        named = any(a.lower() in said for a in [node.display_name, *node.name_aliases] if a)
        notes = "; ".join(n.text for n in node.notes[-_NOTES if named else -1 :])
        if named:
            notes = "; ".join(filter(None, [notes, _between(app, ctx, node)]))
        lines.append(f"{node.display_name}{about}" + (f": {notes}" if notes else ""))
    return lines


def _felt(mood) -> str:
    """(a hard moment, they were low): how it was for them then is half of what there is to remember. Good or hard is said
    outright, because a 7B model remembered nine out of thirty as acing the test."""
    word = SOUNDS.get(mood.dominant_label) if abs(mood.valence) >= FELT else None
    return f" (a {'good' if mood.valence > 0 else 'hard'} moment, they were {word})" if word else ""


def _no_longer_now(summary: str) -> str:
    """"Is seeing Meghana" was so when it was written down."""
    return re.sub(r"^(Is|Has|Was) (?=\w)", "", summary)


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
    relationship = ctx.relationship = app.relationship.load()
    said = [r["content"] for r in app.messages.history(limit=_LATELY) if r["role"] == "user"]
    facts = facts_for(app.memories.active_semantic(ctx.user_id), app.embedder.embed(ctx.message))
    known = [in_words(f, lambda then: app.clock.ago(then, ctx.now), ctx.now) for f in facts]
    if uwm and uwm.psychological_model.preferred_support_style:
        known.append(f"What helps them: {uwm.psychological_model.preferred_support_style}")
    if uwm:
        known += [
            f"Avoid: {t.description}"
            for t in sorted(uwm.psychological_model.known_triggers, key=lambda t: t.evidence_count, reverse=True)[:_AVOID]
        ]
    last_times, earlier = _log(app, ctx)
    style = PostgresFormatProfileStore(app.session_factory, ctx.user_id).load()
    return ReplyBrief(
        name=app.their_name(),
        now=app.clock.in_words(ctx.now),
        last_spoke=_last_spoke(app, ctx),
        familiarity=_familiarity(relationship, said),
        facts=known,
        people=_people_lines(app, ctx),
        goals=[
            in_words_goal(g, lambda then: app.clock.ago(then, ctx.now))
            for g in by_relevance(app.goals.load_by_status(OPEN), ctx.message, ctx.now, app.embedder.similarity)[:_GOALS]
        ],
        ongoing=[s.description for s in current_situations(uwm, ctx.now)[:_ONGOING]],
        memories=[
            f"{s.fuzzy_temporal_label}, they told you: {_no_longer_now(s.memory.summary)}"
            f"{about(app, s.memory)}{_felt(s.memory.emotion_vector)}"
            f"{gone_by(s.memory.summary, app.clock.today(s.memory.created_at), app.clock.today(ctx.now))}"
            for s in ctx.recalled_memories
        ],
        bad_news=ctx.emotion_intent.primary_emotion.valence <= HARD, good_news=ctx.conversation_mode == "celebration",
        remembering=asks_to_remember(ctx.message), kept=ctx.kept,
        looking_back=ctx.looking_back,
        last_times=last_times,
        earlier=earlier,
        nova_self=[b.statement for b in _self_beliefs(app)], moment=moment_lines(app, ctx),
        asked_length=style.asked_length, bullets=style.wants_bullets,
        max_chars=reply_length(
            ctx.conversation_mode,
            app.clock.band(ctx.now),
            ctx.emotion_intent.background_state,
            relationship.response_length_preference,
        )
        + (400 if style.asked_length == "long" else 0),
    )


def _unknown(brief: ReplyBrief, message: str, history: list) -> str:
    """The words of a question about the past that nothing Nova holds mentions. A 7B model asked "what did I tell you about
    my cat?" with no cat anywhere will describe the cat; no instruction in the abstract stops it, a plain fact does."""
    if not brief.remembering:
        return ""
    held = " ".join(
        [
            brief.name,
            *brief.facts,
            *brief.people,
            *brief.ongoing,
            *brief.goals,
            *brief.memories,
            *brief.kept,
            *brief.looking_back,
            *brief.last_times,
            brief.earlier,
            *(turn["content"] for turn in history),
        ]
    ).lower()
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
