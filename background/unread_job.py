"""Reads what Nova answered and never got to think about: the model stopped in between, or the computer was shut.

Without this a message read once and missed was missed for good, however much it mattered."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.clock import as_utc
from api.writers.keeping import keep
from backend.layer3_reasoning import EmotionClassification, EmotionIntentPacket
from backend.pipeline.turn import TurnContext

_LOOK_BACK = timedelta(days=30)


def _as_it_was(app, row: dict) -> TurnContext:
    """The turn as the Keeper would have seen it: that day's calendar, that mood, and nothing said since."""
    felt = row["emotion"] or {}
    mood = EmotionClassification(felt.get("dominant_label", "neutral"), felt.get("valence", 0.0), felt.get("arousal", 0.0))
    return TurnContext(app.default_user_id, row["content"], as_utc(row["created_at"]), session_id=row["session_key"],
                       emotion_intent=EmotionIntentPacket(primary_emotion=mood), user_message_id=row["message_id"],
                       until_row=row["row_id"] + 2)       # up to her answer


def run(app) -> dict:
    app.post_turn.drain()                       # the last turn may simply still be in the queue
    waiting = app.messages.unread(datetime.now(UTC) - _LOOK_BACK)
    for row in waiting:
        keep(app, _as_it_was(app, row))         # the model is still away: the job fails, and is tried again
    return {"read": len(waiting)}
