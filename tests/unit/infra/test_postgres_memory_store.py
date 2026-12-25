import pytest

pytest.importorskip("sqlalchemy")

from datetime import UTC, datetime

from backend.layer2_memory.schemas import (
    EpisodicMemory,
    IdentityMemory,
)
from infra.db.engine import init_db, make_engine, make_session_factory
from infra.db.memory_store import PostgresMemoryStore


def _store():
    engine = make_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    return PostgresMemoryStore(make_session_factory(engine))


def test_episodic_save_get_and_active_filtering():
    store = _store()
    live = EpisodicMemory(user_id="u1", summary="live", created_at=datetime.now(UTC))
    dead = EpisodicMemory(user_id="u1", summary="dead", is_deleted=True)
    arch = EpisodicMemory(user_id="u1", summary="arch", is_archived=True)
    for m in (live, dead, arch):
        store.save_episodic(m)
    assert store.get_episodic(live.memory_id).summary == "live"
    assert {m.summary for m in store.active_episodic("u1")} == {"live"}
    assert len(store.candidate_memories("u1")) == 2


def test_cross_user_isolation():
    store = _store()
    store.save_episodic(EpisodicMemory(user_id="u1", summary="a"))
    store.save_episodic(EpisodicMemory(user_id="u2", summary="b"))
    assert {m.summary for m in store.active_episodic("u1")} == {"a"}


def test_memory_id_upsert_replaces_not_duplicates():
    store = _store()
    m = EpisodicMemory(user_id="u1", summary="v1")
    store.save_episodic(m)
    m.summary = "v2"
    m.S_current = 0.5
    store.save_episodic(m)
    active = store.active_episodic("u1")
    assert len(active) == 1 and active[0].summary == "v2" and active[0].S_current == 0.5




def test_identity_is_cross_user():
    store = _store()
    store.save_identity(IdentityMemory(statement="values honesty", is_immutable=True))
    beliefs = store.identity_beliefs()
    assert len(beliefs) == 1 and beliefs[0].statement == "values honesty"


