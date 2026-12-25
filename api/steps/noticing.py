"""What this message calls for, in priority order, and what else is worth bringing up.

A small model follows two or three instructions well and ten badly, so at most ``_MAX_LINES`` reach
the prompt. The care lines always come first; an open thread, a goal or an onboarding question is
only added when the moment has room for it."""
from __future__ import annotations

import logging
from datetime import timedelta

from backend.layer1_input import ThreadStatus, due_threads
from backend.layer2_memory.keeper import worth_reading
from backend.layer4_persona import identity_directives
from backend.layer5_relationship import coaching_directive, detect_coaching_opportunity
from backend.layer7_goals import decide_goal_reference
from backend.layer7_goals.progress_monitor import classify_signal_for_goal
from backend.layer11_safety.dependency_monitor import tier_directive

logger = logging.getLogger("nova.api")

_MAX_LINES = 4
_AFTER_CRISIS = timedelta(hours=48)
_TENDER_MODES = {"emotional_support"}
FELT = 0.3
SOUNDS = {"joy": "really happy", "contentment": "content", "pride": "proud", "frustration": "fed up", "anxiety": "worried",
           "sadness": "low", "anger": "angry", "shame": "ashamed", "loneliness": "lonely", "overwhelm": "overwhelmed",
           "despair": "very low", "numbness": "numb", "relief": "relieved"}
_THREAD_REST = timedelta(days=3)
_THREAD_LIFETIME = timedelta(days=21)


def _posture(ctx) -> list[str]:
    ei = ctx.emotion_intent
    if not worth_reading(ctx.message):             # "hey" has no mood; asked for one, the model finds one
        return ["Answer in kind, in one short line. If it is a hello, you could ask how the last thing you two talked about went."]
    mood = ei.primary_emotion
    # Said outright: a small model otherwise takes "nine out of thirty" for a triumph.
    word = SOUNDS.get(mood.primary_label) if abs(mood.valence) >= FELT else None
    sounds = f"They sound {word}. " if word else ""
    if ctx.conversation_mode != "casual" or abs(mood.valence) >= 0.4:
        lines = [sounds + ei.response_instruction]
    elif "?" not in ctx.message:
        lines = [sounds + "Just talk: react to it the way a friend would. No tips, they didn't ask for any."]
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
    relevant = app.goals.get_relevant_goals(
        ctx.message, emotional_state=ctx.emotion_intent.primary_emotion,
        similarity_fn=app.embedder.similarity, now=ctx.now)
    signal = classify_signal_for_goal(ctx.message, relevant[0].goal, app.embedder.similarity) if relevant else None
    decision = decide_goal_reference(
        relevant, signal, ctx.emotion_intent.primary_emotion, ctx.conversation_mode,
        ctx.relationship.stage, now=ctx.now)
    return [decision.response_instruction] if decision.should_reference_goal else []


def _coaching(app, ctx) -> list[str]:
    graph = app.people.load_graph(ctx.user_id)
    if graph is None:
        return []
    opportunity = detect_coaching_opportunity(
        app.people.active_patterns(ctx.user_id), app.people.recent_events(ctx.user_id), graph,
        ctx.conversation_mode, ctx.emotion_intent.primary_emotion, ctx.emotion_intent.background_state,
        ctx.relationship.stage, app.clock.band(ctx.now), now=ctx.now)
    if not opportunity.opportunity_detected or not opportunity.observation_text:
        return []
    pattern = opportunity.triggering_pattern
    if pattern is not None:
        ctx.surfaced.append(lambda: app.people.mark_pattern_surfaced(pattern.pattern_id, ctx.now))
    return [coaching_directive(opportunity)]


def _dependency(app, ctx) -> list[str]:
    last = app.jobs.last("dependency_monitor")
    line = tier_directive(last[1].get("tier", "healthy")) if last else ""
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


def moment_lines(app, ctx) -> list[str]:
    lines = [*_after_crisis(app, ctx), *identity_directives(ctx.message), *_posture(ctx)]
    sources = [_when_and_how, _dependency] if ctx.conversation_mode in _TENDER_MODES else \
        [_when_and_how, _open_thread, _goal, _long_view, _coaching, _dependency, _onboarding]
    for source in sources:
        if len(lines) >= _MAX_LINES:
            break
        try:
            lines += source(app, ctx)
        except Exception:                  # one unavailable source must not cost them the reply
            logger.exception("%s unavailable for this reply", source.__name__)
    return lines[:_MAX_LINES]
