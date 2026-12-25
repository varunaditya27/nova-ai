"""Layer 2 SC-7: fading, and many memories becoming one fact."""
from datetime import UTC, date, datetime, timedelta

from backend.layer2_memory import cluster_detection, decay_rate, decay_sweep, extract_semantic_memory, should_trigger_fce
from backend.layer2_memory.schemas import EpisodicMemory

NOW = datetime(2026, 6, 26, tzinfo=UTC)
TODAY = date(2026, 6, 26)


def episode(vector=(1.0, 0.0), importance=0.4, age=0, **kw):
    return EpisodicMemory(user_id="u", summary="They skipped the gym", embedding=list(vector), importance_score=importance,
                          S_current=1.0, decay_rate=decay_rate(importance), created_at=NOW - timedelta(days=age), **kw)


def test_small_things_fade_in_months_and_defining_ones_never():
    small, big = episode(age=300), episode(importance=1.0, age=3650)
    decay_sweep([small, big], NOW, TODAY)
    assert small.is_archived and not small.is_deleted and not big.is_archived


def test_a_kept_memory_does_not_fade():
    kept = episode(age=3650, is_anchored=True)
    assert decay_sweep([kept], NOW, TODAY) == [] and not kept.is_archived


def test_only_an_expiry_the_user_set_deletes():
    due, later = episode(auto_expiry_date=TODAY), episode(auto_expiry_date=TODAY + timedelta(days=1))
    assert decay_sweep([due, later], NOW, TODAY) == [due] and due.is_deleted and not later.is_deleted


def test_sweeping_often_changes_nothing_extra():
    once, often = episode(age=100), episode(age=100)
    decay_sweep([once], NOW, TODAY)
    for hour in range(48):
        decay_sweep([often], NOW - timedelta(hours=47 - hour), TODAY)
    assert abs(once.S_current - often.S_current) < 0.01


def test_a_chain_of_near_misses_is_not_one_cluster():
    import math
    chain = [episode((math.cos(a), math.sin(a))) for a in (0.0, 0.45, 0.9, 1.35)]
    assert cluster_detection(chain) == []
    assert len(cluster_detection([episode() for _ in range(4)])) == 1


def test_a_defining_moment_is_never_folded_into_a_pattern():
    assert cluster_detection([episode(importance=0.9) for _ in range(5)]) == []


def test_the_fact_is_found_by_meaning_and_its_episodes_rest():
    [cluster] = cluster_detection([episode() for _ in range(3)])
    fact = extract_semantic_memory(cluster, "u", lambda notes: "Often skips the gym", lambda text: [0.0, 1.0], NOW)
    assert fact.statement == "Often skips the gym" and fact.embedding == [0.0, 1.0]
    assert all(e.is_archived for e in cluster.members)


def test_it_looks_for_patterns_after_enough_has_happened():
    assert not should_trigger_fce(2, 400) and should_trigger_fce(3, 14) and should_trigger_fce(50, 1)
