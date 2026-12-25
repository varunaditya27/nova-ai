"""Layer 1's picture of the user's rhythm, read off the message log (docs/layer-1-architecture.md §16)."""
from __future__ import annotations

import uuid
from statistics import mean, median

from api.clock import as_utc
from backend.layer1_input.schemas import UserTemporalProfile
from backend.layer1_input.temporal_resolver import map_circadian_band

_WINDOW = 200                 # recent messages: a current rhythm, not a lifetime average
_MIN_BANDED = 10              # fewer than this and an unseen hour would read as "unusual for them"


def _session_gaps_days(rows: list[dict]) -> list[float]:
    starts: dict[str, object] = {}
    for row in rows:                                  # newest first, so the last write is the earliest
        starts[row["session_key"]] = as_utc(row["created_at"])
    ordered = sorted(starts.values())
    return [(b - a).total_seconds() / 86400 for a, b in zip(ordered, ordered[1:])]


def temporal_profile(app, now) -> tuple[UserTemporalProfile, int | None]:
    """(profile, median message length)."""
    rows = app.messages.history(limit=_WINDOW)
    first = app.messages.first()
    said = [r for r in rows if r["role"] == "user"]
    gaps = _session_gaps_days(rows)
    bands = [map_circadian_band(app.clock.local(r["created_at"]).hour).value for r in said]
    lengths = [len(r["content"]) for r in said if r["content"]]
    profile = UserTemporalProfile(
        user_id=uuid.uuid5(uuid.NAMESPACE_URL, app.default_user_id),
        total_sessions=app.relationship.load().total_sessions,
        relationship_age_days=max(0, (now - as_utc(first["created_at"])).days) if first else 0,
        average_session_frequency_days=mean(gaps) if gaps else 0.0,
        longest_historical_gap_days=max(gaps, default=0.0),
        typical_bands={b: bands.count(b) / len(bands) for b in set(bands)} if len(bands) >= _MIN_BANDED else {},
        last_session_end=as_utc(rows[0]["created_at"]) if rows else None,
        timezone_offset_hours=app.clock.offset_hours(now))
    return profile, int(median(lengths)) if lengths else None
