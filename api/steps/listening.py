"""Layers 1 and 3 on the live path: how the message was written, and what it is like to be them right now."""
from __future__ import annotations

from datetime import timedelta
from statistics import mean, median

from api.clock import as_utc
from api.transcript import earlier_lines
from backend.layer1_input import Rhythm, Typing, part_of_day, vulnerability, worth_noticing
from backend.layer2_memory import current_stressors
from backend.layer3_reasoning import build_emotion_intent_packet
from backend.layer3_reasoning.background_state import WINDOW_DAYS
from backend.layer3_reasoning.llm_classifier import make_classifier

_WINDOW = 200                 # recent messages: a current rhythm, not a lifetime average
_MIN_TIMED = 10               # fewer than this and an unseen hour would read as "unusual for them"
_NEW_SITTING = timedelta(minutes=30)


def _gaps_in_days(rows: list[dict]) -> list[float]:
    starts: dict[str, object] = {}
    for row in rows:                                  # newest first, so the last write is the earliest
        starts[row["session_key"]] = as_utc(row["created_at"])
    ordered = sorted(starts.values())
    return [(b - a).total_seconds() / 86400 for a, b in zip(ordered, ordered[1:])]


def rhythm(app, rows: list[dict]) -> Rhythm:
    said, gaps = [r for r in rows if r["role"] == "user"], _gaps_in_days(rows)
    parts = [part_of_day(app.clock.local(r["created_at"]).hour) for r in said]
    lengths = [len(r["content"]) for r in said if r["content"]]
    return Rhythm(
        sittings=app.relationship.load().total_sessions,
        usual_gap_days=mean(gaps) if gaps else 0.0, longest_gap_days=max(gaps, default=0.0),
        median_length=median(lengths) if lengths else None,
        parts_of_day={p: parts.count(p) / len(parts) for p in set(parts)} if len(parts) >= _MIN_TIMED else {})


def perceive(app, ctx) -> None:
    """Layer 1, onto the context: how much the way this was written suggests a hard time, and what is unusual about it."""
    rows = app.messages.history(limit=_WINDOW)
    silence = ctx.now - as_utc(rows[0]["created_at"]) if rows else None
    ctx.answers_outreach = app.messages.last_was_outreach()
    raw = ctx.client_metadata
    typing = Typing(raw.get("user_typing_started_at"), raw.get("peak_draft_length_chars") or 0)
    theirs = rhythm(app, rows)
    when = {"part_of_day": app.clock.band(ctx.now), "gap_days": silence.total_seconds() / 86400 if silence else 0.0,
            "opened_it": (silence is None or silence >= _NEW_SITTING) and not ctx.answers_outreach}
    ctx.vulnerability = vulnerability(ctx.message, typing, theirs, received_at=ctx.now,
                                      last_reply_at=as_utc(app.messages.last_from("nova", ctx.session_id)), **when)
    ctx.noticed = worth_noticing(ctx.message, typing, theirs, **when)


def classify(app, ctx):
    uwm = app.memories.load_uwm(ctx.user_id)
    reader = make_classifier(
        lambda system, prompt: app.read_json(system, [], prompt),
        recent_fn=lambda: earlier_lines(app, ctx, 4))
    return build_emotion_intent_packet(
        ctx.message, now=ctx.now, llm_fn=reader, vulnerability=ctx.vulnerability,
        moods=app.messages.moods_since(ctx.now - timedelta(days=WINDOW_DAYS)),
        active_stressors=current_stressors(uwm, ctx.now),
        closeness=app.relationship.load().tie_strength)
