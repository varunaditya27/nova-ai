"""Layer 2 SC-7: let ordinary memories fade, and turn repeated ones into something Nova simply knows."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.indexing import unindex
from backend.layer2_memory import cluster_detection, decay_sweep, extract_semantic_memory, should_trigger_fce
from backend.layer2_memory.schemas import AuditEvent, AuditEventType

_SYSTEM = ("You find what several notes about one person have in common. Reply with one short sentence in the "
           "third person that is true of all of them and names the specific thing. No preamble.")


def _audit(app, now, kind, memory_id, reason) -> None:
    app.audit.append(AuditEvent(user_id=app.default_user_id, timestamp=now, event_type=kind,
                                memory_id=memory_id, reason=reason, triggered_by="consolidation"))


def _find_patterns(app, now) -> int:
    clusters = cluster_detection(app.memories.active_episodic(app.default_user_id))
    for cluster in clusters:
        fact = extract_semantic_memory(
            cluster, app.default_user_id,
            lambda notes: app.write_text(_SYSTEM, "\n".join(f"- {n}" for n in notes), max_tokens=60).strip(),
            app.embedder.embed, now)
        app.memories.save_semantic(fact)
        for episode in cluster.members:
            app.memories.save_episodic(episode)
        _audit(app, now, AuditEventType.MEMORY_CONSOLIDATED, fact.memory_id,
               f"{len(cluster.members)} similar memories became one fact")
    return len(clusters)


def run(app) -> dict:
    now, uid = datetime.now(UTC), app.default_user_id
    faded = decay_sweep(app.memories.active_episodic(uid), now, app.clock.today(now))
    for episode in faded:
        app.memories.save_episodic(episode)
        if episode.is_deleted:
            app.memories.delete_episodic(episode.memory_id)
            unindex(app, [episode.memory_id])
            _audit(app, now, AuditEventType.MEMORY_DELETED_BY_DECAY, episode.memory_id, "Its expiry date came")
        elif episode.is_archived:
            _audit(app, now, AuditEventType.MEMORY_ARCHIVED, episode.memory_id, "It faded")

    last = app.jobs.last("memory_consolidation")
    looked_at = datetime.fromisoformat(last[1]["looked_at"]) if last and last[1].get("looked_at") else None
    since = looked_at or now - timedelta(days=3650)
    fresh = len(app.memories.recent_episodic(uid, since))
    patterns = 0
    if should_trigger_fce(fresh, (now - since).total_seconds() / 86400):
        patterns, looked_at = _find_patterns(app, now), now
    return {"faded": sum(e.is_archived for e in faded), "expired": sum(e.is_deleted for e in faded),
            "patterns": patterns, "looked_at": looked_at.isoformat() if looked_at else None}
