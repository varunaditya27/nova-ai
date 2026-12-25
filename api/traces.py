"""Everything that came out of a message, so that forgetting it can be complete.

Each note Nova takes carries the id of the message it was taken from. A note that only these messages
support goes; one the user has also said elsewhere stays, minus these."""
from __future__ import annotations

from collections.abc import Iterable

import infra.db.models as m
from api.indexing import unindex
from backend.layer7_goals import GoalStatus
from infra.db.engine import session_scope

REDACTED = "[You asked me to forget this.]"
_ALL_GOALS = [status.value for status in GoalStatus]


def drop_episode(app, memory_id: str) -> int:
    app.memories.delete_episodic(memory_id)
    unindex(app, [memory_id])
    app.messages.drop_echo(memory_id)
    return 1


def _only(sources: list[str], ids: set[str]) -> bool:
    return bool(sources) and set(sources) <= ids


def _from_memory(app, ids: set[str], keep: str) -> int:
    uid, places = app.default_user_id, 0
    for episode in app.memories.candidate_memories(uid):
        if ids & set(episode.source_message_ids) and str(episode.memory_id) != keep:
            places += drop_episode(app, str(episode.memory_id))
    for fact in [*app.memories.active_semantic(uid), *app.memories.ended_semantic(uid)]:
        if _only(fact.source_message_ids, ids):
            app.memories.forget_semantic(fact.memory_id)
            places += 1
            continue
        kept = [e for e in fact.earlier if not ids & set(e.source_message_ids)]
        if len(kept) != len(fact.earlier):
            places += len(fact.earlier) - len(kept)
            fact.earlier = kept
            app.memories.save_semantic(fact)
    return places


def _from_world(app, ids: set[str]) -> int:
    world = app.memories.load_uwm(app.default_user_id)
    if world is None:
        return 0
    life, mind = world.life_context, world.psychological_model
    situations = [s for s in life.active_situations if not _only(s.source_message_ids, ids)]
    triggers = [t for t in mind.known_triggers if not _only(t.source_message_ids, ids)]
    places = len(life.active_situations) - len(situations) + len(mind.known_triggers) - len(triggers)
    if _only(mind.support_source_message_ids, ids):
        mind.preferred_support_style, mind.support_source_message_ids = None, []
        places += 1
    if places:
        life.active_situations, mind.known_triggers = situations, triggers
        app.memories.save_uwm(world)
    return places


def _from_people(app, ids: set[str]) -> int:
    graph = app.people.load_graph(app.default_user_id)
    if graph is None:
        return 0
    places = app.people.forget_events(app.default_user_id, ids)
    for person_id, node in list(graph.nodes.items()):
        if _only(node.source_message_ids, ids):
            del graph.nodes[person_id]
            places += 1 + app.people.forget_person(app.default_user_id, person_id)
            continue
        kept = [n for n in node.notes if n.message_id not in ids]
        places += len(node.notes) - len(kept)
        node.notes, node.source_message_ids = kept, [i for i in node.source_message_ids if i not in ids]
    app.people.save_graph(graph)
    return places


def _drop_outreach(app, item_id: str) -> int:
    """A message Nova was going to send, or did, because of this."""
    app.queue.delete(item_id)
    return app.messages.redact_outreach(item_id, REDACTED)


def _from_plans(app, ids: set[str], said: set[str]) -> int:
    places = 0
    for thread in app.threads.get_all():
        if thread.source_message_id in ids:
            app.threads.delete(thread.thread_id)
            places += 1 + _drop_outreach(app, f"thread-{thread.thread_id}")
    for goal in app.goals.load_by_status(_ALL_GOALS):
        if goal.source_message_id in ids or goal.raw_statement in said:
            places += 1 + sum(_drop_outreach(app, i.item_id) for i in app.queue.for_goal(goal.goal_id))
            app.goals.delete(goal.goal_id)
            continue
        events = [e for e in goal.signal_events if e.source_message_id not in ids and e.evidence_text not in said]
        notes = [n for n in goal.notes if n.source_message_id not in ids]
        gone = len(goal.signal_events) - len(events) + len(goal.notes) - len(notes)
        if gone:
            goal.signal_events, goal.notes = events, notes
            app.goals.save(goal)
            places += gone
    return places


def _from_story(app, ids: set[str]) -> int:
    gone = [e.event_id for e in app.longitudinal.life_events() if e.source_message_id in ids]
    with session_scope(app.session_factory) as s:
        for event_id in gone:
            s.query(m.LifeEventRow).filter_by(user_id=app.default_user_id, event_id=event_id).delete()
        for row in s.query(m.LifeCalendarEntry).filter_by(user_id=app.default_user_id):
            if row.payload.get("associated_id") in gone:
                s.delete(row)
    return len(gone)


def _from_errands(app, ids: set[str]) -> int:
    """What they asked her to note or remind them of, and her having said it."""
    records = app.records.forget(ids)
    return len(records) + app.tools.actions.forget(ids, records) + sum(_drop_outreach(app, f"reminder-{r}") for r in records)


def _from_log(app, ids: set[str]) -> int:
    """The note of a sitting it was said in goes; the job writes it again from what is left."""
    return app.sittings.unwrite({row["session_key"] for i in ids if (row := app.messages.get(i))})


def forget_sources(app, message_ids: Iterable[str], keep_memory: str = "") -> int:
    """The messages, the replies to them, and every note taken from them. Returns how many places."""
    ids = {i for i in message_ids if i}
    if not ids:
        return 0
    said = {row["content"] for i in ids if (row := app.messages.get(i))}
    return (_from_memory(app, ids, keep_memory) + _from_world(app, ids) + _from_people(app, ids)
            + _from_plans(app, ids, said) + _from_story(app, ids) + _from_errands(app, ids)
            + _from_log(app, ids) + app.messages.redact_exchange(ids, REDACTED))
