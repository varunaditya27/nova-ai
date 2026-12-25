"""Tests for SC-7 Forgetting & Consolidation Engine (architecture doc §9)."""

from datetime import datetime
from uuid import uuid4

from backend.layer2_memory import forgetting_engine as fce
from backend.layer2_memory.embedding import DeterministicEmbedder
from backend.layer2_memory.schemas import EpisodicMemory

NOW = datetime(2026, 6, 26)
EMB = DeterministicEmbedder(dim=64)


def _ep(text="exam anxiety", **kw):
    base = dict(user_id=uuid4(), summary=text, embedding=EMB.embed(text),
                created_at=NOW, last_decay_computed_at=NOW)
    base.update(kw)
    return EpisodicMemory(**base)


# ── Trigger conditions (§9.2) ────────────────────────────────────────────────








# ── Decay sweep (§9.3) ───────────────────────────────────────────────────────












# ── Cluster detection (§9.4) ─────────────────────────────────────────────────
def test_cluster_detection_groups_similar_and_requires_three():
    a, b, c = _ep("exam anxiety"), _ep("exam anxiety"), _ep("exam anxiety")
    odd = _ep("favorite pizza topping")
    clusters = fce.cluster_detection([a, b, c, odd], threshold=0.85, min_members=3)
    assert len(clusters) == 1
    assert set(id(m) for m in clusters[0].members) == {id(a), id(b), id(c)}


def test_cluster_detection_ignores_small_groups():
    a, b = _ep("exam anxiety"), _ep("exam anxiety")
    clusters = fce.cluster_detection([a, b], threshold=0.85, min_members=3)
    assert clusters == []


# ── Semantic extraction (§9.5) ───────────────────────────────────────────────
