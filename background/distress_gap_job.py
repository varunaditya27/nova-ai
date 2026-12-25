"""Layer 6 intake (§9.2): they left after a hard conversation and have been quiet since."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from backend.layer6_proactivity import on_post_distress_gap

_LOOKBACK = timedelta(days=30)


def run(app) -> dict:
    now = datetime.now(UTC)
    moods = app.messages.moods_since(now - _LOOKBACK)
    if not moods:
        return {"queued": False}
    last = moods[-1]
    gap_days = (now - last.created_at).days
    since = [e for e in app.memories.recent_episodic(app.default_user_id, last.created_at - timedelta(days=1))]
    about = since[-1].summary if since else "They were having a hard time when you last talked"
    item = on_post_distress_gap(session_summary=about, episode_id=str(last.created_at.date()),
                                end_valence=last.emotion_vector.valence, gap_days=gap_days, now=now)
    if item is None:
        return {"queued": False, "gap_days": gap_days}
    item.item_id = f"distressgap-{last.created_at:%Y%m%d%H%M}"
    return {"queued": app.queue.propose(item), "gap_days": gap_days}
