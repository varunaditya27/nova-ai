"""Layer 10 SC-5 + SC-4: the dates that come round. Milestones with Nova, and the anniversaries of what
happened to them; each one that has a story gets a look back written from what is on record."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.records import began_on, emotional_records, episodic_records, narrator
from backend.layer6_proactivity import on_calendar_entry_due, on_retrospective_ready
from backend.layer7_goals.schemas import GoalStatus
from backend.layer10_longitudinal.life_calendar import LifeCalendar, add_years, map_entry_to_retrospective_type
from backend.layer10_longitudinal.progress_tracker import compute_progress_snapshot
from backend.layer10_longitudinal.retrospective import generate_retrospective, generate_year_in_review
from backend.layer10_longitudinal.schemas import CalendarEntry, Layer6Action

_ANNUAL = "nova_relationship_day365"


def _calendar(app) -> LifeCalendar | None:
    """The stored calendar, with anything new since the last look written in."""
    calendar = LifeCalendar()
    calendar.entries = app.longitudinal.calendar_entries()
    if not calendar.entries:
        began = began_on(app)
        if began is None:
            return None
        calendar.register_new_user(app.default_user_id, began)
    known = {e.associated_id for e in calendar.entries if e.associated_id}
    for event in app.longitudinal.life_events():
        if event.event_id not in known:
            calendar.register_life_event(event)
    return calendar


def _next_year(app, entry) -> CalendarEntry:
    return CalendarEntry(
        user_id=app.default_user_id, date=entry.date + timedelta(days=365), entry_type=_ANNUAL,
        title="Another year with Nova", priority=entry.priority, is_recurring=True,
        layer6_action=Layer6Action(action_type="queue_for_next_session", urgency="within_week"))


def run(app) -> dict:
    calendar = _calendar(app)
    if calendar is None:
        return {"entries": 0}
    now, uid = datetime.now(UTC), app.default_user_id
    today = app.clock.today(now)
    due = calendar.check_and_fire_due_entries(uid, today)
    for entry in due:
        if entry.entry_type == _ANNUAL:
            calendar.add_entry(_next_year(app, entry))
    app.longitudinal.save_calendar_entries(calendar.entries)
    if not due:
        return {"entries": len(calendar.entries), "fired": 0}

    goals = app.goals.load_by_status([s.value for s in GoalStatus])
    episodes, moods = episodic_records(app), emotional_records(app)
    weeks, arc = app.longitudinal.summaries(period="weekly"), app.longitudinal.load_narrative_arc()
    progress = compute_progress_snapshot(uid, today, moods, [], goals, episodes)
    looked_back = 0
    for entry in due:
        kind = map_entry_to_retrospective_type(entry)
        if kind is None:
            item = on_calendar_entry_due(entry, now=now)
            item.item_id = f"calendar-{entry.entry_id}"
        else:
            anchor = add_years(today, -max(1, entry.lookback_days // 365)) if entry.lookback_days \
                else entry.date
            packet = generate_retrospective(kind, anchor, today, arc, weeks, progress, goals, episodes,
                                            narrate_fn=narrator(app))
            app.longitudinal.save_retrospective(packet)
            item = on_retrospective_ready(packet, now=now)
            item.item_id, looked_back = f"retro-{packet.packet_id}", looked_back + 1
        app.queue.propose(item)
        if entry.entry_type == _ANNUAL:
            app.longitudinal.save_year_in_review(generate_year_in_review(
                uid, entry.date - timedelta(days=365), entry.date, arc, weeks, progress, goals,
                narrate_fn=narrator(app)))
    return {"entries": len(calendar.entries), "fired": len(due), "retrospectives": looked_back}
