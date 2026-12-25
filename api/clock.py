"""The user's own clock: every "today", "tonight" and "this week" in the app comes from here.

Storage is UTC. Words are local. The model never sees a timestamp (Layer 1's fuzzy-time invariant);
it sees "Friday evening, 25 December 2026", which is what a person in the room would know.
"""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from backend.layer1_input.temporal_resolver import make_fuzzy_labeler, map_circadian_band

_PART_OF_DAY = {"late_night": "late at night", "early_morning": "early morning", "morning": "morning",
                "afternoon": "afternoon", "evening": "evening", "night": "night"}


_ORDINAL = {1: "st", 2: "nd", 3: "rd"}


def as_utc(moment: datetime | None) -> datetime | None:
    """SQLite drops tzinfo on the way back; stored values are always UTC."""
    if moment is None:
        return None
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def iso(moment: datetime | None) -> str | None:
    """For JSON: always UTC and always saying so, or a browser would read it as its own local time."""
    return as_utc(moment).isoformat() if moment is not None else None


class Clock:
    def __init__(self, config: dict) -> None:
        self.zone = ZoneInfo((config.get("system") or {}).get("timezone") or "UTC")

    def local(self, moment: datetime | None = None) -> datetime:
        return (as_utc(moment) or datetime.now(UTC)).astimezone(self.zone)

    def today(self, moment: datetime | None = None) -> date:
        return self.local(moment).date()

    def offset_hours(self, moment: datetime | None = None) -> float:
        return self.local(moment).utcoffset().total_seconds() / 3600

    def band(self, moment: datetime | None = None) -> str:
        return map_circadian_band(self.local(moment).hour).value

    def at(self, day: date, hour: int) -> datetime:
        """``hour`` o'clock on a local day, as UTC."""
        return datetime(day.year, day.month, day.day, hour, tzinfo=self.zone).astimezone(UTC)

    def in_words(self, moment: datetime | None = None) -> str:
        now = self.local(moment)
        return f"{now:%A} {_PART_OF_DAY.get(self.band(moment), '')}, {now.day} {now:%B %Y}".replace(" ,", ",")

    def ago(self, then: datetime, now: datetime) -> str:
        """"yesterday", "on Tuesday", "eight months ago, in April"."""
        return make_fuzzy_labeler(as_utc(now), self.offset_hours(now))(as_utc(then))

    def day_words(self, moment: datetime) -> str:
        day = self.local(moment)
        return f"{day:%A} the {day.day}{_ORDINAL.get(day.day if day.day in (11, 12, 13) else day.day % 10, 'th')}"

    def calendar(self, moment: datetime | None = None, days: int = 10) -> str:
        """The next days with their weekdays, so "on Wednesday" can be resolved without arithmetic."""
        today = self.today(moment)
        ahead = [today + timedelta(days=n) for n in range(1, days + 1)]
        return (f"Today is {today:%A} {today.isoformat()}. "
                + ", ".join(f"{d:%a} {d.isoformat()}" for d in ahead) + ".")
