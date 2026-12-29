import pytest

pytest.importorskip("sqlalchemy")

from datetime import UTC, datetime

from backend.layer7_goals.schemas import Goal
from infra.db.engine import init_db, make_engine, make_session_factory
from infra.db.goal_store import PostgresGoalStore


def _store(user="u1"):
    engine = make_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    return PostgresGoalStore(make_session_factory(engine), user)


def test_add_get_and_status_filter():
    store = _store()
    store.save(Goal(goal_id="g1", title="run 5k", status="active"))
    store.save(Goal(goal_id="g2", title="read more", status="paused"))
    assert store.get("g1").title == "run 5k"
    assert [g.goal_id for g in store.load_by_status(["active"])] == ["g1"]


def test_goal_id_upsert_and_update():
    store = _store()
    store.save(Goal(goal_id="g1", title="v1", status="active"))
    store.save(Goal(goal_id="g1", title="v2", status="active"))
    active = store.load_by_status(["active"])
    assert len(active) == 1 and active[0].title == "v2"


def test_cross_user_isolation():
    engine = make_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    f = make_session_factory(engine)
    PostgresGoalStore(f, "u1").save(Goal(goal_id="g1", title="a", status="active"))
    PostgresGoalStore(f, "u2").save(Goal(goal_id="g2", title="b", status="active"))
    assert [g.title for g in PostgresGoalStore(f, "u1").load_by_status(["active"])] == ["a"]


def test_get_is_user_scoped_no_cross_tenant_read():
    engine = make_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    f = make_session_factory(engine)
    PostgresGoalStore(f, "u1").save(Goal(goal_id="g1", title="a", status="active"))
    # A store bound to u2 must not read u1's goal by id.
    assert PostgresGoalStore(f, "u2").get("g1") is None
    assert PostgresGoalStore(f, "u1").get("g1").title == "a"


def test_the_story_of_a_goal_survives_and_older_rows_load():
    import infra.db.models as m
    from backend.layer7_goals.schemas import GoalNote
    from infra.db.engine import session_scope
    store, now = _store(), datetime.now(UTC)
    store.save(Goal(goal_id="g1", title="run", status="active", notes=[GoalNote("why", "to clear her head", now, "m1")]))
    assert store.get("g1").notes[0].text == "to clear her head"
    with session_scope(store._sf) as s:
        s.add(m.Goal(user_id="u1", goal_id="old", status="active", payload={
            "goal_id": "old", "title": "read", "status": "active", "momentum_score": 0.3, "obstacles_noted": [],
            "habits": [{"title": "read", "habit_id": "h", "status": "active", "frequency": "daily"}],
            "signal_events": [{"event_type": "progress_positive", "timestamp": now.isoformat(), "event_id": "e", "confidence": 1}]}))
    assert store.get("old").habits[0].title == "read" and store.get("old").notes == []
