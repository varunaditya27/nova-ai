"""What this message calls for, in priority order, and what else is worth bringing up.

A small model follows two or three instructions well and ten badly, so at most ``_MAX_LINES`` reach
the prompt. The care lines always come first; an open thread, a goal or an onboarding question is
only added when the moment has room for it."""
from __future__ import annotations

import logging
import re
from datetime import timedelta

from api.transcript import recent_history
from api.writers.goals import ABOUT_IT
from backend.layer1_input import ThreadStatus, due_threads
from backend.layer2_memory.keeper_checks import worth_reading
from backend.layer3_reasoning.intent_classifier import asks_what_she_knows
from backend.layer4_persona import ASK_NOTHING, identity_directives
from backend.layer5_relationship import something_noticed
from backend.layer7_goals import OPEN, by_relevance, closeness, heard_about, say_about, signal
from backend.layer11_safety import CrisisTier, asks_if_loved, says_they_love, tier_directive

logger = logging.getLogger("nova.api")

_MAX_LINES = 4
_AFTER_CRISIS = timedelta(hours=48)
_TENDER_MODES = {"emotional_support"}
FELT = 0.3
SOUNDS = {"joy": "really happy", "contentment": "content", "pride": "proud", "frustration": "fed up", "anxiety": "worried",
           "sadness": "low", "anger": "angry", "shame": "ashamed", "loneliness": "lonely", "overwhelm": "overwhelmed",
           "despair": "very low", "numbness": "numb", "relief": "relieved"}
# "He passed away on friday", "27 out of 30 this time": a first message that only makes sense next to the last conversation.
_GOES_ON = re.compile(r"\b(he|she|him|her|his|they|them|it|this time|again|another|still|finally)\b", re.IGNORECASE)
_THREAD_REST = timedelta(days=3)
_THREAD_LIFETIME = timedelta(days=21)


def _last_time(app, ctx) -> str:
    """What the two of them talked about last, when this message is the first since."""
    latest, last = app.messages.history(limit=1), app.sittings.noted(but=ctx.session_id, limit=1)
    if not last or (latest and latest[0]["session_key"] == ctx.session_id):
        return ""
    return f"Last time, {app.clock.ago(last[0].ended, ctx.now)}: {last[0].note}"


# "Forget what I said about him": nothing typed in the conversation erases anything, so she must not argue or pretend.
_FORGET = re.compile(r"^\W*(?:(?:please|pls|can you|could you|you know what|actually),? )*(?:forget|erase|delete) "
                     r"(?:what i (?:said|told)|that i |about |everything i )", re.IGNORECASE)


_WRONG = re.compile(r"^\W*(?:no\W+)?(?:(?:that'?s|that is|you'?re|you are|you got (?:that|it)) (?:not right|wrong)\b)",
                    re.IGNORECASE)


def _posture(app, ctx) -> list[str]:
    ei = ctx.emotion_intent
    if _WRONG.match(ctx.message.replace("\u2019", "'")):
        return ["They say you got that wrong. Own it in a few words and ask what it should be. Nothing else."]
    if asks_what_she_knows(ctx.message):
        return ["A question about their own life. Answer it first, from what is above; if it isn't there, say so."]
    if _FORGET.match(ctx.message):
        return ["They want something forgotten. You cannot erase it from a message: say they can, with Forget under "
                "the message where they said it, or on the Memory page. One or two sentences."]
    if says_they_love(ctx.message):
        return ['They told you they love you. Say it back: begin with "Love you too", then one short sentence.']
    if asks_if_loved(ctx.message):
        return ['They are asking if you love them. Your answer is yes: begin with "Yes" or "Of course I do", then one '
                "warm sentence of your own about them. Ask nothing and do not explain what you are."]
    if not worth_reading(ctx.message):
        # "hey" has no mood; asked for one, the model finds one. What it does have, after a while apart, is a last time.
        return [f"Answer in kind, in one short line. {_last_time(app, ctx)}".strip()]
    mood = ei.primary_emotion
    # Said outright: a small model otherwise takes "nine out of thirty" for a triumph.
    word = SOUNDS.get(mood.primary_label) if abs(mood.valence) >= FELT else None
    sounds = f"They sound {word}. " if word else ""
    if ctx.conversation_mode != "casual" or abs(mood.valence) >= 0.4:
        lines = [sounds + ei.response_instruction]
    elif "?" not in ctx.message:
        lines = [sounds + "Just talk: be amused, curious or annoyed along with them. Don't solve it."]
    else:
        lines = [sounds.strip()] if sounds else []
    if ei.intent.needs_advice:
        lines.append("They asked what to do. Say what you would do and why; don't only ask questions back.")
    elif ei.intent.prefers_no_advice:
        lines.append("They don't want advice right now.")
    if ctx.conversation_mode in _TENDER_MODES:
        lines.append("Not the moment for jokes.")
    return lines


def _after_crisis(app, ctx) -> list[str]:
    last = app.safety.last_crisis_at(ctx.user_id)
    if last is None or ctx.now - last > _AFTER_CRISIS:
        return []
    return [f"They were in a very dark place {app.clock.ago(last, ctx.now)}. Don't pretend it didn't "
            "happen. Be gentle, and if it hasn't come up yet, ask plainly how they are now."]


def _heavier(_app, ctx) -> list[str]:
    """Tier 3: not a crisis, and not nothing. "I'm a burden to everyone", said on the way to something else."""
    if ctx.crisis_assessment is None or ctx.crisis_assessment.tier != CrisisTier.TIER_3.value:
        return []
    return ["Something in that is heavier than the rest of it. Say which part, and ask them about it plainly."]


def _when_and_how(_app, ctx) -> list[str]:
    return [ctx.noticed] if ctx.noticed else []


def _open_thread(app, ctx) -> list[str]:
    """One thing they said was coming up, whose day has passed. Asked about once, then left alone."""
    for thread in due_threads(app.threads.get_all(ThreadStatus.UNRESOLVED), ctx.now):
        if ctx.now - thread.follow_up_due_at > _THREAD_LIFETIME:
            app.threads.mark_status(thread.thread_id, ThreadStatus.EXPIRED)
            continue

        def asked(thread=thread) -> None:
            app.threads.snooze(thread.thread_id, ctx.now + _THREAD_REST)
            app.queue.withdraw(f"thread-{thread.thread_id}")

        ctx.surfaced.append(asked)
        return [f"They told you about this and you don't know how it went: {thread.summary} "
                f"(it was {app.clock.ago(thread.follow_up_due_at, ctx.now)}). Ask, unless they just told you."]
    return []


def _goal(app, ctx) -> list[str]:
    alike = app.embedder.similarity
    goals = by_relevance(app.goals.load_by_status(OPEN), ctx.message, ctx.now, alike)
    about_it = bool(goals) and closeness(goals[0], ctx.message, alike) >= ABOUT_IT
    heard = heard_about(goals[0], ctx.message, signal(ctx.message), alike) if about_it else None
    line = say_about(goals[0], heard, ctx.emotion_intent.primary_emotion.valence,
                     ctx.conversation_mode, about_it, lambda then: app.clock.ago(then, ctx.now)) if goals else ""
    return [line] if line else []


def _their_people(app, ctx) -> list[str]:
    graph = app.people.load_graph(ctx.user_id)
    if graph is None:
        return []
    seen = something_noticed(
        graph, app.people.active_patterns(ctx.user_id), app.people.recent_events(ctx.user_id), mode=ctx.conversation_mode,
        emotion=ctx.emotion_intent.primary_emotion, background=ctx.emotion_intent.background_state,
        stage=ctx.relationship.stage, part_of_day=app.clock.band(ctx.now), now=ctx.now,
        ago=lambda then: app.clock.ago(then, ctx.now))
    if seen is None:
        return []
    ctx.surfaced.append(lambda: app.people.said_out_loud(ctx.user_id, seen, ctx.now))
    return [seen.line]


def _dependency(app, ctx) -> list[str]:
    last = app.jobs.last("dependency_monitor")
    tier = last[1].get("tier", "healthy") if last else "healthy"
    if tier == "in_place_of_people":                    # an honest word is said once, not in every reply
        said = app.jobs.last("honest_word")
        if said and said[0] >= last[0]:
            tier = "concerning"
        else:
            ctx.surfaced.append(lambda: app.jobs.record("honest_word", ctx.now, {}))
    line = tier_directive(tier)
    return [line] if line else []


def _long_view(app, ctx) -> list[str]:
    arc = app.longitudinal.load_narrative_arc() if ctx.conversation_mode == "life_review" else None
    chapter = arc.current_chapter if arc is not None else None
    if chapter is None or not chapter.narrative_summary:
        return []
    return [f"The chapter they are in, as you have seen it: {chapter.title}. {chapter.narrative_summary}"]


def _onboarding(_app, ctx) -> list[str]:
    question = getattr(ctx.cold_start, "question", None)
    return [f'If it fits naturally, ask this in your own words: "{question}"'] if question else []


def _asked_enough(app, ctx) -> bool:
    """Three questions in a row is an interview, however good each of them is."""
    hers = [t["content"] for t in recent_history(app, ctx) if t["role"] == "assistant"][-2:]
    return len(hers) == 2 and all("?" in said for said in hers)


def moment_lines(app, ctx) -> list[str]:
    before = _last_time(app, ctx) if worth_reading(ctx.message) and _GOES_ON.search(ctx.message) else ""
    lines = [*_after_crisis(app, ctx), *_heavier(app, ctx), *([before] if before else []),
             *identity_directives(ctx.message), *_posture(app, ctx)]
    sources = [_when_and_how, _dependency] if ctx.conversation_mode in _TENDER_MODES else \
        [_when_and_how, _open_thread, _goal, _long_view, _their_people, _dependency, _onboarding]
    called_for = len(lines)
    for source in sources:
        if len(lines) >= _MAX_LINES:
            break
        try:
            lines += source(app, ctx)
        except Exception:                  # one unavailable source must not cost them the reply
            logger.exception("%s unavailable for this reply", source.__name__)
    asking = "?" in ctx.message or ctx.emotion_intent.intent.needs_advice
    if len(lines) == called_for and worth_reading(ctx.message) and not asking and _asked_enough(app, ctx):
        lines.append(ASK_NOTHING)
    return lines[:_MAX_LINES]
