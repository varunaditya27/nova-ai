"""Layer 6 on the live path: when Nova writes first, and how it lands.

What she sends goes into the conversation itself, so it is there when the app opens, she remembers
having said it, and an answer to it is an answer."""
from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Optional

from api.clock import as_utc
from api.steps.replying import build_brief
from api.transcript import recent_history
from backend.layer3_reasoning.background_state import WINDOW_DAYS, compute_background_state
from backend.layer3_reasoning.schemas import EmotionIntentPacket
from backend.layer4_persona import build_system_prompt, polish
from backend.layer6_proactivity import (
    ProactiveQueueManager,
    classify_initiative,
    evaluate_timing_gate,
    generate_proactive_message,
)
from backend.layer6_proactivity.response_tracker import unanswered_backoff
from backend.layer6_proactivity.schemas import ProactiveItem, UserTimingContext
from backend.layer11_safety import run_all_checks
from backend.pipeline import TurnContext

logger = logging.getLogger("nova.jobs")

_CRISIS_QUIET = timedelta(hours=48)
_CANDIDATES = 5


def _timing(app, now: datetime, mood) -> UserTimingContext:
    uid = app.default_user_id
    sent = sorted((i for i in app.queue.load(statuses=["sent", "responded"]) if i.sent_at),
                  key=lambda i: i.sent_at, reverse=True)
    last_sent = as_utc(sent[0].sent_at) if sent else None
    last_message = as_utc(app.messages.last_interaction_at())
    moods = app.messages.moods_since(now - timedelta(days=WINDOW_DAYS))
    last_crisis = app.safety.last_crisis_at(uid)
    relationship = app.relationship.load()
    quiet_until = app.settings.get("outreach_quiet_until", None)
    quiet_end = datetime.fromisoformat(quiet_until) if quiet_until else None
    return UserTimingContext(
        circadian_band=app.clock.band(now),
        minutes_since_last_message=int((now - last_message).total_seconds() // 60) if last_message else 9999,
        hours_since_last_proactive_message=(now - last_sent).total_seconds() / 3600 if last_sent else 9999.0,
        last_proactive_sent_at=last_sent, bes_trend=mood.bes_label,
        proactive_messages_sent_today=sum(app.clock.today(i.sent_at) == app.clock.today(now) for i in sent),
        min_gap_hours=unanswered_backoff([i.status == "responded" for i in sent]),
        last_session_crisis_flag=last_crisis is not None and now - last_crisis < _CRISIS_QUIET,
        last_session_end_valence=moods[-1].emotion_vector.valence if moods else 0.0,
        relationship_stage=relationship.stage, tie_strength=relationship.tie_strength,
        user_preferences={"proactive_all_enabled": app.settings.get("outreach_enabled", True)},
        is_in_quiet_period=quiet_end is not None and now < quiet_end, quiet_period_end=quiet_end)


def _write_as_nova(app, now: datetime, mood):
    """The same Nova who answers: her prompt, their facts, the recent conversation."""
    ctx = TurnContext(user_id=app.default_user_id, message="", now=now,
                      emotion_intent=EmotionIntentPacket(background_state=mood),
                      input_packet=SimpleNamespace(due_threads=[]))
    brief = build_brief(app, ctx)
    brief.moment = []
    system, history = build_system_prompt(brief), recent_history(app, ctx)
    return lambda instruction: polish(
        app.llm_clients["system2"].complete(instruction, system=system, history=history, max_tokens=120))


def say_first(app, text: str, item_id: str, now: datetime) -> str:
    """Put a message from Nova into the conversation; the open app picks it up from there."""
    return app.messages.append("nova", text, session_key="", created_at=now, proactive_item_id=item_id)


def check(app, now: Optional[datetime] = None) -> dict:
    """One look at the queue. At most one message goes out, and usually none."""
    now = now or datetime.now(UTC)
    if app.onboarding.state()["cold_start_active"]:
        return {"sent": 0, "reason": "still getting to know each other"}
    mood = compute_background_state(app.messages.moods_since(now - timedelta(days=WINDOW_DAYS)), now=now)
    timing = _timing(app, now, mood)
    gap_days = timing.minutes_since_last_message // 1440
    queue = ProactiveQueueManager(app.queue.load(statuses=["pending", "deferred"]))
    queue.recompute_all(mood.bes_label, now, gap_days)
    expired = queue.expire(now)
    result = {"queued": len(queue.items) - len(expired), "expired": len(expired), "sent": 0, "reason": "nothing due"}
    for item in queue.top_candidates(_CANDIDATES):
        kind = classify_initiative(item, bes_trend=mood.bes_label, relationship_stage=timing.relationship_stage,
                                   session_gap_days=gap_days)
        decision = evaluate_timing_gate(item, kind, timing, now=now)
        result["reason"] = decision.reason
        if decision.action != "send_now":
            continue
        text = generate_proactive_message(item, kind, _write_as_nova(app, now, mood))
        if text is None or run_all_checks(text).violations:
            item.send_attempt_count += 1
            result["reason"] = "could not find the right words"
            continue
        say_first(app, text, item.item_id, now)
        item.status, item.sent_at, item.generated_message = "sent", now, text
        result.update(sent=1, reason="sent")
        break
    app.queue.save_all(queue.items)
    return result


def waiting(app, now: Optional[datetime] = None) -> Optional[tuple[ProactiveItem, dict]]:
    """The message Nova sent that they have not answered yet, if it is still the last thing said."""
    latest = app.messages.history(limit=1)
    if not latest or not latest[0]["proactive_item_id"]:
        return None
    return app.queue.get(latest[0]["proactive_item_id"]), latest[0]
