"""The dates that come round: days with Nova, and the anniversaries of what happened to them, every year."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from backend.layer10_longitudinal.schemas import CalendarEntry, CalendarEntryType, LifeEvent

_Type = CalendarEntryType
_WITH_NOVA = (
    (30, _Type.NOVA_RELATIONSHIP_DAY30, "A month of talking"),
    (100, _Type.NOVA_RELATIONSHIP_DAY100, "A hundred days of talking"),
    (365, _Type.NOVA_RELATIONSHIP_DAY365, "A year of talking"),
)


def add_years(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:  # 29 February
        return day.replace(year=day.year + years, day=28)


def days_with_nova(user_id: str, began: date) -> list[CalendarEntry]:
    return [CalendarEntry(user_id, began + timedelta(days=days), kind.value, title) for days, kind, title in _WITH_NOVA]


def anniversary(event: LifeEvent, years: int) -> CalendarEntry:
    return CalendarEntry(
        event.user_id,
        add_years(event.event_date, years),
        _Type.LIFE_EVENT_ANNIVERSARY.value,
        f"{years} year{'' if years == 1 else 's'} since: {event.title}",
        associated_id=event.event_id,
        lookback_days=365 * years,
    )


def fire_due(entries: list[CalendarEntry], today: date, now: datetime) -> list[CalendarEntry]:
    """The ones whose day has come, each once. What comes round every year is put down for the next one."""
    due = [e for e in entries if not e.has_fired and e.date <= today]
    for entry in due:
        entry.has_fired, entry.fired_at = True, now
        if entry.entry_type == _Type.NOVA_RELATIONSHIP_DAY365.value:
            entries.append(
                CalendarEntry(entry.user_id, add_years(entry.date, 1), entry.entry_type, "Another year of talking")
            )
    return due
