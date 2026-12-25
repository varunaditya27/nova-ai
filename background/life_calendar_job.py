"""Layer 10: the dates that come round. Days with Nova, and the anniversaries of what happened to them; an anniversary
gets a look back, a year with Nova gets the whole year."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from api.clock import as_utc
from api.records import began_on, emotional_records, episodic_records, goals_moved, narrator
from backend.layer6_proactivity import on_a_day_come_round, on_look_back
from backend.layer7_goals import GoalStatus
from backend.layer10_longitudinal import add_years, anniversary, days_with_nova, fire_due, look_back, year_in_review
from backend.layer10_longitudinal.schemas import CalendarEntry, CalendarEntryType


def _calendar(app, today: date) -> list[CalendarEntry]:
    """The stored entries, with the next anniversary of every life event among them."""
    entries = app.longitudinal.calendar_entries()
    began = began_on(app)
    if not entries and began is not None:
        entries = days_with_nova(app.default_user_id, began)
    waiting = {e.associated_id for e in entries if e.associated_id and not e.has_fired}
    for event in app.longitudinal.life_events():
        if event.event_id not in waiting:
            fired = [e.date.year for e in entries if e.associated_id == event.event_id]
            entries.append(
                anniversary(
                    event,
                    max([today.year - 1 if today > event.event_date else event.event_date.year, *fired])
                    + 1
                    - event.event_date.year,
                )
            )
    return entries


def _then(app, day: date) -> list[str]:
    """What they were working toward on that day."""
    goals = app.goals.load_by_status([s.value for s in GoalStatus])
    return [
        g.title
        for g in goals
        if g.created_at
        and app.clock.today(as_utc(g.created_at)) <= day
        and not (g.status in ("completed", "abandoned") and app.clock.today(as_utc(g.status_changed_at)) < day)
    ]


def run(app) -> dict:
    now = datetime.now(UTC)
    today, uid = app.clock.today(now), app.default_user_id
    entries = _calendar(app, today)
    due = fire_due(entries, today, now)
    app.longitudinal.save_calendar_entries(entries)
    looked_back = 0
    for entry in due:
        if entry.entry_type == CalendarEntryType.LIFE_EVENT_ANNIVERSARY.value:
            then = add_years(today, -max(1, entry.lookback_days // 365))
            packet = look_back(
                uid,
                then,
                today,
                occasion=entry.title,
                episodes=episodic_records(app),
                moods=emotional_records(app),
                goals_then=_then(app, then),
                since=goals_moved(app, then, today),
                narrate_fn=narrator(app),
            )
            app.longitudinal.save_retrospective(packet)
            app.queue.propose(on_look_back(packet.packet_id, packet.headline, packet.narrative_reflection, now))
            looked_back += 1
            continue
        app.queue.propose(on_a_day_come_round(entry.entry_id, entry.title, now))
        if entry.entry_type == CalendarEntryType.NOVA_RELATIONSHIP_DAY365.value:
            starts = add_years(entry.date, -1)
            app.longitudinal.save_year_in_review(
                year_in_review(
                    uid,
                    starts,
                    entry.date - timedelta(days=1),
                    weeks=app.longitudinal.summaries(period="weekly"),
                    goals=goals_moved(app, starts, entry.date),
                    narrate_fn=narrator(app),
                )
            )
    return {"entries": len(entries), "fired": len(due), "retrospectives": looked_back}
