"""Layer 6: they have gone quiet. After a hard conversation Nova thinks of them within days; otherwise only once it has been
much longer than usual for them."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.clock import as_utc
from api.steps.listening import rhythm
from backend.layer6_proactivity import on_long_silence, on_quiet_after_a_hard_talk

_LOOK_BACK = timedelta(days=30)


def _last_talk(app, left_at: datetime) -> str:
    """What it was about: the note of that sitting, or the last moment in it."""
    noted = app.sittings.noted(limit=1)
    if noted:
        return noted[0].note
    moments = app.memories.recent_episodic(app.default_user_id, left_at - timedelta(days=1))
    return moments[-1].summary if moments else ""


def run(app) -> dict:
    now, left_at = datetime.now(UTC), as_utc(app.messages.last_from("user"))
    if left_at is None:
        return {"queued": False}
    moods = app.messages.moods_since(now - _LOOK_BACK)
    about = _last_talk(app, left_at)
    item = moods and on_quiet_after_a_hard_talk(about or "They were having a hard time when you last talked", left_at,
                                                moods[-1].emotion_vector.valence, now)
    if not item and about:
        item = on_long_silence(about, left_at, rhythm(app, app.messages.history(limit=200)).usual_gap_days, now)
    return {"queued": bool(item) and app.queue.propose(item), "gap_days": (now - left_at).days}
