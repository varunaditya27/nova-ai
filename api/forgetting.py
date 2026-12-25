"""Forgetting, for real (Layer 12 SC-2).

A memory leaves traces: the message it came from, what Nova said back, the notes under later replies,
the thread it opened, the anniversary it set, the chapter written from it. Forgetting reaches all of
them, and hands back a signed receipt that says so without saying what it was."""
from __future__ import annotations

from datetime import UTC, datetime

from api.traces import REDACTED, drop_episode, forget_sources
from backend.layer2_memory.audit import AuditEvent, AuditEventType
from backend.layer12_privacy.receipts import issue, load_or_create_key
from infra.db.privacy_audit import PostgresPrivacyAudit
from infra.db.story_forgetting import forget_backing


def receipt_key(app) -> bytes:
    return load_or_create_key(app.setting("system", "data_dir", "nova-data"))


def _receipt(app, kind: str, reference: str, places: int) -> str:
    now = datetime.now(UTC)
    receipt = issue(receipt_key(app), kind=kind, reference=reference, places=places, at=now)
    PostgresPrivacyAudit(app.session_factory, app.default_user_id).append(
        f"forget_{kind}", {"reference": reference, "places": places})
    app.audit.append(AuditEvent(user_id=app.default_user_id, timestamp=now, memory_id=reference,
                                event_type=AuditEventType.MEMORY_DELETED_BY_USER,
                                reason=f"The user asked to forget a {kind}", triggered_by="forget"))
    return receipt


def _rewrite_story(app, memory_ids: set[str]) -> int:
    """Entries written from a forgotten memory are thrown away and written again without it."""
    touched = forget_backing(app.session_factory, app.longitudinal, app.default_user_id, memory_ids)
    if touched:
        app.jobs.clear("narrative_arc")
    return touched


def forget_memory(app, memory_id: str, and_messages: bool = True) -> str | None:
    """Forget a moment. None if there is no such memory (or it is already forgotten)."""
    episode = app.memories.get_episodic(memory_id)
    if episode is None or episode.is_deleted:
        return None
    places = drop_episode(app, memory_id) + _rewrite_story(app, {memory_id})
    if and_messages:
        places += forget_sources(app, episode.source_message_ids, keep_memory=memory_id)
    return _receipt(app, "memory", memory_id, places)


def forget_fact(app, fact_id: str, and_messages: bool = False) -> str | None:
    fact = app.memories.get_semantic(fact_id)
    if fact is None or not fact.statement:
        return None
    sources = [*fact.source_message_ids, *(i for e in fact.earlier for i in e.source_message_ids)]
    app.memories.forget_semantic(fact_id)
    return _receipt(app, "fact", fact_id, 1 + (forget_sources(app, sources) if and_messages else 0))


def forget_person(app, person_id: str, and_messages: bool = False) -> str | None:
    graph = app.people.load_graph(app.default_user_id)
    node = graph.nodes.pop(person_id, None) if graph else None
    if node is None:
        return None
    app.people.save_graph(graph)
    places = 1 + app.people.forget_person(app.default_user_id, person_id)
    return _receipt(app, "person", person_id,
                    places + (forget_sources(app, node.source_message_ids) if and_messages else 0))


def forget_situation(app, situation_id: str) -> str | None:
    uwm = app.memories.load_uwm(app.default_user_id)
    kept = [s for s in uwm.life_context.active_situations if str(s.situation_id) != situation_id] if uwm else []
    if uwm is None or len(kept) == len(uwm.life_context.active_situations):
        return None
    uwm.life_context.active_situations = kept
    app.memories.save_uwm(uwm)
    return _receipt(app, "situation", situation_id, 1)


def forget_message(app, message_id: str) -> str | None:
    """Forget one exchange and whatever Nova took from it."""
    message = app.messages.get(message_id)
    if message is None or message["redacted"]:
        return None
    source = message_id if message["role"] == "user" else app.messages.answered_by(message_id)
    ids = {source} if source else set()
    memories = {str(e.memory_id) for e in app.memories.candidate_memories(app.default_user_id)
                if ids & set(e.source_message_ids)}
    places = _rewrite_story(app, memories) + (forget_sources(app, ids) if ids else
                                              app.messages.redact({message_id}, REDACTED))
    return _receipt(app, "message", message_id, places)


def correct_fact(app, fact_id: str, text: str) -> bool:
    """The user's own wording replaces Nova's, and she does not argue."""
    fact = app.memories.get_semantic(fact_id)
    if fact is None or fact.is_deprecated:
        return False
    fact.statement, fact.embedding = text, app.embedder.embed(text)
    fact.confidence, fact.last_confirmed_at = 1.0, datetime.now(UTC)
    app.memories.save_semantic(fact)
    return True
