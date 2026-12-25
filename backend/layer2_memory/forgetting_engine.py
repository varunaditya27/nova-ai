"""SC-7 · Forgetting & Consolidation Engine (architecture doc §9).

How Nova learns without fine-tuning. Runs periodically (background job, never per-message)
and performs three operations: decay sweep → cluster detection → semantic extraction. Repeated
episodic patterns compress into stable semantic facts; the episodes behind them, and the ones that
fade, are archived. Nothing here deletes, except a memory whose user-set expiry date has come.
"""

from __future__ import annotations

import math
import operator
from collections.abc import Callable
from datetime import date, datetime
from uuid import UUID

from . import memory_strength as ms
from .schemas import EpisodicCluster, EpisodicMemory, SemanticMemory, SemanticMemoryType

# Run clustering after this many new episodes, or this long after the last run (§9.2).
EPISODE_COUNT_TRIGGER = 50
CALENDAR_DAYS_TRIGGER = 14

# Clustering parameters (§9.4).
CLUSTER_SIMILARITY_THRESHOLD = 0.85
CLUSTER_MIN_MEMBERS = 3
CLUSTER_MAX_EPISODES = 400            # most recent first; keeps the pairwise pass bounded
# A defining moment is never folded into a generalisation ("often feels sad about pets").
KEEP_WHOLE_IMPORTANCE = 0.8
_RESWEEP_HOURS = 20                   # strength changes over days; sweeping hourly rewrites every row

# A generalizer: cluster member summaries → one stable statement. Production wires an LLM;
# tests inject a deterministic function.
Generalizer = Callable[[list[str]], str]


def should_trigger_fce(new_episodes: int, days_since: float) -> bool:
    """Whether to look for patterns, given activity since the last run (§9.2)."""
    return new_episodes >= CLUSTER_MIN_MEMBERS and (
        new_episodes >= EPISODE_COUNT_TRIGGER or days_since >= CALENDAR_DAYS_TRIGGER)


def decay_sweep(episodes: list[EpisodicMemory], now: datetime, today: date) -> list[EpisodicMemory]:
    """Let strengths fade (§9.3). Mutates and returns only the episodes that need saving."""
    changed = []
    for ep in episodes:
        if ep.is_deleted or ep.is_archived:
            continue
        if ep.auto_expiry_date is not None and today >= ep.auto_expiry_date:
            ep.is_deleted = True               # the user asked for this date; it is not a fade
            changed.append(ep)
            continue
        since = (now - (ep.last_decay_computed_at or ep.created_at or now)).total_seconds() / 3600.0
        if ep.is_anchored or since < _RESWEEP_HOURS:
            continue
        ep.S_current = ms.decayed_strength(ep.S_current, ep.decay_rate, since / 24.0)
        ep.last_decay_computed_at = now
        ep.is_archived = ms.has_faded(ep.S_current)
        changed.append(ep)
    return changed


def _unit(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


def cluster_detection(
    episodes: list[EpisodicMemory],
    threshold: float = CLUSTER_SIMILARITY_THRESHOLD,
    min_members: int = CLUSTER_MIN_MEMBERS,
) -> list[EpisodicCluster]:
    """Greedy complete-linkage clustering over embeddings (§9.4).

    An episode joins the first cluster whose *every* member it resembles, so a chain of loosely
    related episodes cannot merge. One pass over the newest ``CLUSTER_MAX_EPISODES``: O(n²) dot
    products, where re-scanning every pair per merge was O(n³) and stalled at a few hundred.
    """
    active = [e for e in episodes if not (e.is_deleted or e.is_archived or e.is_anchored)
              and e.embedding and e.importance_score < KEEP_WHOLE_IMPORTANCE]
    active = active[-CLUSTER_MAX_EPISODES:]
    units = [_unit(e.embedding) for e in active]
    groups: list[list[int]] = []
    for i, unit in enumerate(units):
        for group in groups:
            if all(sum(map(operator.mul, unit, units[j])) >= threshold for j in group):
                group.append(i)
                break
        else:
            groups.append([i])
    return [EpisodicCluster(members=[active[i] for i in g]) for g in groups if len(g) >= min_members]


def extract_semantic_memory(
    cluster: EpisodicCluster,
    user_id: UUID,
    generalize_fn: Generalizer,
    embed_fn: Callable[[str], list[float]],
    now: datetime,
    memory_type: SemanticMemoryType = SemanticMemoryType.BEHAVIORAL_TENDENCY,
) -> SemanticMemory:
    """Compress a cluster into one stable semantic memory and archive its members (§9.5). The fact
    carries an embedding (without one it can never be recalled) and its members' source messages
    (so forgetting it reaches the transcript)."""
    summaries = [e.summary for e in cluster.members]
    statement = generalize_fn(summaries)
    most_recent = cluster.most_recent_episode

    semantic = SemanticMemory(
        user_id=user_id,
        memory_type=memory_type,
        statement=statement,
        embedding=embed_fn(statement),
        confidence=min(0.5 + 0.05 * len(cluster.members), 0.95),
        supporting_episode_ids=[e.memory_id for e in cluster.members],
        evidence_count=len(cluster.members),
        created_at=now,
        last_confirmed_at=most_recent.created_at if most_recent else now,
        source_message_ids=sorted({m for e in cluster.members for m in e.source_message_ids}),
    )

    for ep in cluster.members:
        ep.consolidated_into = semantic.memory_id
        ep.is_archived = True
    return semantic
