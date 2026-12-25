"""The Keeper on the live path (Layer 2 §12): read the turn once, put each note where it belongs."""
from __future__ import annotations

import logging
from datetime import date, timedelta
from uuid import uuid4

from api.indexing import index_episode
from api.transcript import earlier_lines
from api.when import anchored, day_named
from api.writers.people import note_people
from backend.layer1_input import NarrativeThread, ThreadStatus
from backend.layer2_memory import (
    cosine_similarity,
    current_situations,
    decay_rate,
    end,
    end_situation,
    new_fact,
    note_situation,
    note_support,
    read_turn,
    reword,
    same_subject,
)
from backend.layer2_memory.audit import AuditEvent, AuditEventType
from backend.layer2_memory.schemas import EmotionVector, EpisodicMemory, UserWorldModel
from backend.layer6_proactivity import on_thread_due
from backend.layer10_longitudinal.schemas import LifeEvent

logger = logging.getLogger("nova.api")

_KNOWN_FACTS = 24
_KNOWN_THREADS = 6
_ASK_AT = 19                         # the evening of the day itself: "how did it go?"
_LIFE_EVENT_SIGNIFICANCE = 0.8
_SAME_THREAD = 0.8


def _facts_in_question(app, ctx, facts) -> list:
    """The facts this message could be changing: the ones closest to it, not the ones learned last."""
    if len(facts) <= _KNOWN_FACTS:
        return facts
    cue = app.embedder.embed(ctx.message)
    return sorted(facts, key=lambda f: cosine_similarity(f.embedding, cue), reverse=True)[:_KNOWN_FACTS]


def _known(app, ctx, facts, situations, threads) -> tuple[dict[str, str], dict[str, object]]:
    text, items = {}, {}
    for prefix, rows, words in (("F", _facts_in_question(app, ctx, facts), lambda f: f.statement),
                                ("S", situations, lambda s: s.description),
                                ("T", threads[-_KNOWN_THREADS:], lambda t: t.summary)):
        for n, row in enumerate(rows, 1):
            text[f"{prefix}{n}"], items[f"{prefix}{n}"] = words(row), row
    return text, items


def _in_plain_dates(notes, message: str, today: date) -> None:
    """Every note is written to still make sense in a year."""
    def fix(text: str) -> str:
        return anchored(text, today, said=message)

    notes.facts = [fix(f) for f in notes.facts]
    notes.changed = [(i, fix(now) if now else None) for i, now in notes.changed]
    for person in notes.people:
        person["note"] = fix(person["note"])
    for situation in notes.ongoing:
        situation["what"] = fix(situation["what"])
    if notes.moment:
        notes.moment["summary"] = fix(notes.moment["summary"])


def _coming_up(notes, message: str, today: date) -> dict | None:
    """The one dated thing ahead to ask about later. The day is read from their words, not the model's."""
    day = day_named(message, today)
    if notes.follow_up:
        about, when = notes.follow_up["about"], day or notes.follow_up["date"]
    elif notes.ongoing and day:
        about, when = notes.ongoing[0]["what"], day
    else:
        return None
    return {"about": anchored(about, today, said=message), "date": when} if when >= today else None


def _audit(app, ctx, kind: AuditEventType, memory_id, reason: str) -> None:
    app.audit.append(AuditEvent(user_id=ctx.user_id, timestamp=ctx.now, event_type=kind,
                                memory_id=memory_id, session_id=ctx.session_id, reason=reason,
                                triggered_by="keeper"))


def _keep_facts(app, ctx, notes, facts, items) -> None:
    for fact_id, now_true in notes.changed:
        fact = items[fact_id]
        if now_true:
            reword(fact, now_true, app.embedder.embed(now_true), ctx.now, ctx.user_message_id, changed=True)
        else:
            end(fact, ctx.now)
        app.memories.save_semantic(fact)
        _audit(app, ctx, AuditEventType.MEMORY_UPDATED, fact.memory_id, "The user said this changed")
    for fact_id in notes.confirmed:
        fact = items[fact_id]
        reword(fact, fact.statement, fact.embedding, ctx.now, ctx.user_message_id)
        app.memories.save_semantic(fact)
    live = [f for f in facts if not f.is_deprecated]
    for text in notes.facts:
        vector = app.embedder.embed(text)
        fact = same_subject(live, text, vector)
        if fact is None:
            fact = new_fact(ctx.user_id, text, vector, ctx.now, ctx.user_message_id)
            live.append(fact)
            _audit(app, ctx, AuditEventType.MEMORY_CREATED, fact.memory_id, "The user said this")
        else:
            reword(fact, text, vector, ctx.now, ctx.user_message_id)
            _audit(app, ctx, AuditEventType.MEMORY_UPDATED, fact.memory_id, "The user said this again")
        app.memories.save_semantic(fact)


def _keep_moment(app, ctx, moment: dict) -> None:
    emotion = ctx.emotion_intent.primary_emotion
    episode = EpisodicMemory(
        user_id=ctx.user_id, session_id=ctx.session_id, summary=moment["summary"],
        topic_tags=moment["topics"], embedding=app.embedder.embed(moment["summary"]), created_at=ctx.now,
        emotion_vector=EmotionVector(emotion.valence, emotion.arousal, emotion.primary_label),
        importance_score=moment["importance"], S_current=1.0, decay_rate=decay_rate(moment["importance"]),
        source_message_ids=[ctx.user_message_id])
    app.memories.save_episodic(episode)
    index_episode(app, episode)
    _audit(app, ctx, AuditEventType.MEMORY_CREATED, episode.memory_id, "A moment worth remembering")


def _keep_world(app, ctx, notes, items) -> None:
    if not (notes.name or notes.ongoing or notes.ended or notes.helps or notes.upsets):
        return
    uwm = app.memories.load_uwm(ctx.user_id) or UserWorldModel(user_id=ctx.user_id, created_at=ctx.now)
    uwm.profile.preferred_name = notes.name or uwm.profile.preferred_name
    for item in notes.ended:
        end_situation(uwm, items[item].situation_id, ctx.now)
    for situation in notes.ongoing:
        note_situation(uwm, situation["what"], situation["stressful"], ctx.now, ctx.user_message_id)
    note_support(uwm, notes.helps, notes.upsets, ctx.user_message_id)
    app.memories.save_uwm(uwm)
    _audit(app, ctx, AuditEventType.UWM_UPDATED, None, "What is going on in their life changed")


def _keep_threads(app, ctx, notes, ahead, threads, items) -> None:
    for item in notes.answered:
        app.threads.mark_status(items[item].thread_id, ThreadStatus.RESOLVED)
        app.queue.withdraw(f"thread-{items[item].thread_id}")
    if ahead is None or any(app.embedder.similarity(t.summary, ahead["about"]) >= _SAME_THREAD for t in threads):
        return
    due = max(app.clock.at(ahead["date"], _ASK_AT), ctx.now + timedelta(hours=3))
    thread = NarrativeThread(
        thread_id=uuid4(), summary=ahead["about"], created_at=ctx.now, follow_up_due_at=due,
        emotional_weight=ctx.emotion_intent.primary_emotion.intensity,
        source_message_id=ctx.user_message_id)
    app.threads.save(thread)
    item = on_thread_due(thread, now=ctx.now)
    item.item_id = f"thread-{thread.thread_id}"
    app.queue.propose(item)


def keep(app, ctx) -> None:
    facts = app.memories.active_semantic(ctx.user_id)
    situations = current_situations(app.memories.load_uwm(ctx.user_id), ctx.now)
    threads = app.threads.get_all(ThreadStatus.UNRESOLVED)
    known, items = _known(app, ctx, facts, situations, threads)
    notes = read_turn(ctx.message, known=known, calendar=app.clock.calendar(ctx.now),
                      before=earlier_lines(app, ctx, 6), complete_fn=app.read_json)
    if app.messages.get(ctx.user_message_id)["redacted"]:        # forgotten while it was being read
        return
    ahead = _coming_up(notes, ctx.message, app.clock.today(ctx.now))
    _in_plain_dates(notes, ctx.message, app.clock.today(ctx.now))
    _keep_facts(app, ctx, notes, facts, items)
    if notes.moment:
        _keep_moment(app, ctx, notes.moment)
    _keep_world(app, ctx, notes, items)
    _keep_threads(app, ctx, notes, ahead, threads, items)
    note_people(app, ctx, notes.people)
    if notes.life_event:
        app.longitudinal.save_life_event(LifeEvent(
            event_id=uuid4().hex, user_id=ctx.user_id, title=notes.life_event["title"],
            category=notes.life_event["kind"], event_date=app.clock.today(ctx.now),
            significance_score=_LIFE_EVENT_SIGNIFICANCE, detected_at=ctx.now,
            source_message_id=ctx.user_message_id))
