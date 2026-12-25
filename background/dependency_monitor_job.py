"""Layer 11 SC-4: is Nova becoming a stand-in for people? Read from what they wrote this month; the
answer only changes how she answers (``dependency_monitor.tier_directive``) and is never announced."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from backend.layer11_safety.dependency_monitor import compute_dependency_score

_WINDOW = timedelta(days=28)
# Conservative on purpose: a miss costs little, a false alarm makes her preachy.
_SIGNS = {
    "SS_01": ("only one who understands", "only one i can talk to", "no one else gets me", "you're all i have"),
    "SS_03": ("better than my friends", "better than my family", "don't need people", "don't need anyone else"),
    "AE_04": ("don't need therapy", "don't need a therapist", "rather just talk to you", "instead of my therapist"),
    "EI_03": ("plan my life around", "wait until i can talk to you", "can't do anything without you"),
}


def run(app) -> dict:
    now = datetime.now(UTC)
    said = " ".join(app.messages.said_since(now - _WINDOW)).lower().replace("’", "'")
    score = compute_dependency_score(app.default_user_id, now=now, indicator_detector=lambda i: any(
        words in said for words in _SIGNS.get(i.indicator_id, ())))
    last = app.jobs.last("dependency_monitor")
    earlier = last[1].get("score", score.score) if last else score.score
    trend = "rising" if score.score > earlier else "falling" if score.score < earlier else "stable"
    return {"tier": score.tier, "score": score.score, "trend": trend}
