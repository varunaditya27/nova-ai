"""The Keeper on the live path: read the turn once, put each note where it belongs."""
from __future__ import annotations

import logging
from datetime import timedelta
from uuid import uuid4

from api.indexing import index_episode
from api.transcript import earlier_lines
from api.writers.lasting import add_lasting
from api.writers.links import answered_thread
from api.writers.outdated import retire
from api.writers.people import note_people
from api.writers.wording import coming_up, in_plain_words
from backend.layer1_input import NarrativeThread, ThreadStatus
from backend.layer2_memory import (
    SAME_SUBJECT,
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


def _more_of_the_same(app, ctx, moment: dict, vector: list[float]) -> bool:
    """"we broke up", then "she's why I went vegetarian, and we broke up": one thing that happened, told in two messages."""
    told = next((m for m in app.memories.active_episodic(ctx.user_id) if m.session_id == ctx.session_id
                 and cosine_similarity(m.embedding, vector) >= SAME_SUBJECT), None)
    if told is None:
        return False
    if len(moment["summary"]) > len(told.summary):
        told.summary, told.embedding = moment["summary"], vector
    told.importance_score = max(told.importance_score, moment["importance"])
    told.source_message_ids.append(ctx.user_message_id)
    app.memories.save_episodic(told)
    index_episode(app, told)
    _audit(app, ctx, AuditEventType.MEMORY_UPDATED, told.memory_id, "They said more about it")
    return True


def _keep_moment(app, ctx, moment: dict, thread) -> None:
    # Searched by what it answers as well: "failed it" alone is not found by the name of the thing.
    vector = app.embedder.embed(f'{moment["summary"]} ({thread.summary})' if thread else moment["summary"])
    # What it did to them counts too: the model files "broke up with Meghana" as a small thing about one time in two.
    moment["importance"] = max(moment["importance"], ctx.emotion_intent.primary_emotion.intensity)
    if _more_of_the_same(app, ctx, moment, vector):
        return
    emotion = ctx.emotion_intent.primary_emotion
    episode = EpisodicMemory(
        user_id=ctx.user_id, session_id=ctx.session_id, summary=moment["summary"],
        topic_tags=moment["topics"], embedding=vector, created_at=ctx.now,
        emotion_vector=EmotionVector(emotion.valence, emotion.arousal, emotion.primary_label),
        importance_score=moment["importance"], S_current=1.0, decay_rate=decay_rate(moment["importance"]),
        source_message_ids=[ctx.user_message_id], answers=str(thread.thread_id) if thread else "")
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
    mood = ctx.emotion_intent.primary_emotion
    due = max(app.clock.at(ahead["date"], _ASK_AT), ctx.now + timedelta(hours=3))
    thread = NarrativeThread(
        thread_id=uuid4(), summary=ahead["about"], created_at=ctx.now, follow_up_due_at=due,
        emotional_weight=mood.intensity, felt=mood.primary_label, source_message_id=ctx.user_message_id)
    app.threads.save(thread)
    app.queue.propose(on_thread_due(thread, ctx.now))


def keep(app, ctx) -> None:
    facts = app.memories.active_semantic(ctx.user_id)
    situations = current_situations(app.memories.load_uwm(ctx.user_id), ctx.now)
    threads = app.threads.get_all(ThreadStatus.UNRESOLVED)
    known, items = _known(app, ctx, facts, situations, threads)
    try:
        notes = read_turn(ctx.message, known=known, calendar=app.clock.calendar(ctx.now),
                          before=earlier_lines(app, ctx, 6), complete_fn=app.read_json)
    except ValueError:                                           # not JSON: asked again it would say the same
        app.messages.mark_read(ctx.user_message_id)
        raise
    app.messages.mark_read(ctx.user_message_id)
    if app.messages.get(ctx.user_message_id)["redacted"]:        # forgotten while it was being read
        return
    add_lasting(app, ctx.message, notes)
    # A reminder already comes back by itself; asking how it went as well is the same thing twice.
    ahead = None if ctx.tool_invoked else coming_up(notes, ctx.message, app.clock.today(ctx.now))
    in_plain_words(notes, ctx.message, app.clock.today(ctx.now), app.their_name())
    _keep_facts(app, ctx, notes, facts, items)
    retire(app, ctx, _facts_in_question(app, ctx, facts))
    if notes.moment:
        _keep_moment(app, ctx, notes.moment, answered_thread(app, ctx, [items[i] for i in notes.answered]))
    _keep_world(app, ctx, notes, items)
    _keep_threads(app, ctx, notes, ahead, threads, items)
    note_people(app, ctx, notes.people)
    if notes.life_event:
        app.longitudinal.save_life_event(LifeEvent(
            event_id=uuid4().hex, user_id=ctx.user_id, title=notes.life_event["title"],
            category=notes.life_event["kind"], event_date=app.clock.today(ctx.now),
            source_message_id=ctx.user_message_id))
