"""Layer 6 on the live path: when Nova writes first, and how it lands.

What she sends goes into the conversation itself, so it is there when the app opens, she remembers
having said it, and an answer to it is an answer."""
from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Optional

from api.clock import as_utc
from api.steps.listening import rhythm
from api.steps.replying import build_brief
from api.transcript import recent_history
from backend.layer3_reasoning.background_state import WINDOW_DAYS, compute_background_state
from backend.layer3_reasoning.schemas import EmotionIntentPacket
from backend.layer4_persona import build_system_prompt, polish, with_other_people
from backend.layer6_proactivity import (
    GAP,
    cannot_wait,
    examples,
    expire,
    priority,
    unanswered_backoff,
    why_not_now,
    why_not_this,
    write_first,
)
from backend.layer6_proactivity.schemas import ItemStatus, ProactiveItem, Timing
from backend.layer11_safety import last_look
from backend.pipeline import TurnContext

logger = logging.getLogger("nova.jobs")

_CRISIS_QUIET = timedelta(hours=48)
_CANDIDATES = 5
_LATELY = 12                 # messages sent, to see which kinds get answered


def _timing(app, now: datetime, mood: str) -> Timing:
    sent = sorted((i for i in app.queue.load(statuses=[ItemStatus.SENT.value, ItemStatus.RESPONDED.value]) if i.sent_at),
                  key=lambda i: i.sent_at, reverse=True)
    last_message, last_crisis = as_utc(app.messages.last_interaction_at()), app.safety.last_crisis_at(app.default_user_id)
    quiet_until = app.settings.get("outreach_quiet_until", None)
    answered = {}
    for item in reversed(sent[:_LATELY]):
        yes, all_ = answered.get(item.item_type, (0, 0))
        answered[item.item_type] = (yes + (item.status == ItemStatus.RESPONDED.value), all_ + 1)
    return Timing(
        now=now, part_of_day=app.clock.band(now), usual_parts=rhythm(app, app.messages.history(limit=200)).parts_of_day,
        minutes_since_last_message=int((now - last_message).total_seconds() // 60) if last_message else 9999,
        last_sent_at=as_utc(sent[0].sent_at) if sent else None,
        sent_today=sum(app.clock.today(i.sent_at) == app.clock.today(now) for i in sent),
        min_gap_hours=unanswered_backoff(i.status == ItemStatus.RESPONDED.value for i in sent), mood=mood,
        after_crisis=last_crisis is not None and now - last_crisis < _CRISIS_QUIET, stage=app.relationship.load().stage,
        enabled=app.settings.get("outreach_enabled", True),
        quiet_until=datetime.fromisoformat(quiet_until) if quiet_until else None, answered=answered)


def _write_as_nova(app, now: datetime, mood):
    """The same Nova who answers: her prompt, their facts, the recent conversation, and how she writes first."""
    ctx = TurnContext(user_id=app.default_user_id, message="", now=now,
                      emotion_intent=EmotionIntentPacket(background_state=mood))
    brief = build_brief(app, ctx)
    brief.moment = []
    system, history = build_system_prompt(brief), [*with_other_people(examples(now)), *recent_history(app, ctx)]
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
    mood = compute_background_state(app.messages.moods_since(now - timedelta(days=WINDOW_DAYS)), now)
    timing = _timing(app, now, mood.bes_label)
    items = app.queue.load(statuses=[ItemStatus.PENDING.value])
    expired = expire(items, now)
    live = sorted((i for i in items if i not in expired), key=lambda i: priority(i, timing), reverse=True)
    held = why_not_now(timing)
    result = {"queued": len(live), "expired": len(expired), "sent": 0, "reason": held if held and live else "nothing due"}
    ready = [i for i in live if cannot_wait(i)] if held == GAP else [] if held else live
    for item in ready[:_CANDIDATES]:
        result["reason"] = why_not_this(item, timing)
        if result["reason"]:
            continue
        text = write_first(item, timing, _write_as_nova(app, now, mood))
        if text is None or last_look(text)[1]:
            item.send_attempt_count += 1
            result["reason"] = "could not find the right words"
            continue
        say_first(app, text, item.item_id, now)
        item.status, item.sent_at = ItemStatus.SENT.value, now
        result.update(sent=1, reason="sent")
        break
    app.queue.save_all(items)
    return result


def waiting(app, now: Optional[datetime] = None) -> Optional[tuple[ProactiveItem, dict]]:
    """The message Nova sent that they have not answered yet, if it is still the last thing said."""
    latest = app.messages.history(limit=1)
    if not latest or not latest[0]["proactive_item_id"]:
        return None
    return app.queue.get(latest[0]["proactive_item_id"]), latest[0]
