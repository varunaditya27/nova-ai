"""Layer 2 SC-7: let ordinary memories fade, and turn repeated ones into something Nova simply knows."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Optional

from api.indexing import unindex
from backend.layer2_memory import (
    cluster_detection,
    decay_sweep,
    extract_semantic_memory,
    remember_before,
    should_trigger_fce,
    worth_comparing,
)
from backend.layer2_memory.audit import AuditEvent, AuditEventType

_SYSTEM = ("You find what several notes about one person have in common. Reply with one short sentence in the "
           "third person that is true of all of them and names the specific thing. No preamble.")
_PAIRS = 12                  # comparisons per run, one short model call each
_COMPARE = """Two notes about one person, taken at different times. Reply with JSON:
{"verdict": "same" | "replaced" | "both"}.
"same": they say the same thing in other words. "replaced": the later note means the earlier one is no longer true.
"both": both can be true at once. When in doubt, "both".
Earlier: Lives in Pune / Later: Has moved to Delhi -> {"verdict": "replaced"}
Earlier: Likes running / Later: Enjoys going for runs -> {"verdict": "same"}
Earlier: Is vegetarian / Later: Loves her mother's sambar -> {"verdict": "both"}
Earlier: Has a sister called Asha / Later: Has a brother -> {"verdict": "both"}"""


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


def _tidy_facts(app, now, since) -> int:
    """Two notes that say one thing become one; a note that a later one makes untrue is retired. Only the older of a pair
    can go: what they said last is what is so."""
    gone: set = set()
    for older, newer in worth_comparing(app.memories.active_semantic(app.default_user_id), since)[:_PAIRS]:
        if {older.memory_id, newer.memory_id} & gone:
            continue
        verdict = _verdict(app, older.statement, newer.statement)
        if verdict not in ("same", "replaced"):
            continue
        if verdict == "same":
            newer.evidence_count += older.evidence_count
            newer.source_message_ids = sorted({*newer.source_message_ids, *older.source_message_ids})
        else:
            remember_before(newer, older.statement, newer.created_at or now, older.source_message_ids)
        app.memories.save_semantic(newer)
        older.is_deprecated = True
        app.memories.save_semantic(older)
        gone.add(older.memory_id)
        _audit(app, now, AuditEventType.MEMORY_UPDATED, older.memory_id,
               "It said the same as a newer note" if verdict == "same" else "A newer note made it untrue")
    return len(gone)


def _verdict(app, older: str, newer: str) -> str:
    try:
        return json.loads(app.read_json(_COMPARE, [], f"Earlier: {older}\nLater: {newer}")).get("verdict", "")
    except (ValueError, AttributeError):                    # not JSON, or not an object: leave both alone
        return ""


def run(app, now: Optional[datetime] = None) -> dict:
    now, uid = now or datetime.now(UTC), app.default_user_id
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
    patterns = tidied = 0
    if should_trigger_fce(fresh, (now - since).total_seconds() / 86400):
        tidied = _tidy_facts(app, now, looked_at)
        patterns, looked_at = _find_patterns(app, now), now
    return {"faded": sum(e.is_archived for e in faded), "expired": sum(e.is_deleted for e in faded),
            "patterns": patterns, "tidied": tidied, "looked_at": looked_at.isoformat() if looked_at else None}
