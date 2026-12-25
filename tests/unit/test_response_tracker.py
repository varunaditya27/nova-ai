"""Tests for SC-5 Response Tracker (architecture doc §7)."""

from datetime import datetime, timedelta

from backend.layer6_proactivity import response_tracker as rt
from backend.layer6_proactivity.schemas import (
    ItemStatus,
    ProactiveItem,
    ProactiveItemType,
    ResponseType,
)

SENT = datetime(2026, 6, 28, 10, 0, 0)


def _item(item_type=ProactiveItemType.GOAL_CHECK_IN.value):
    return ProactiveItem(item_type=item_type, status=ItemStatus.SENT.value)


# ── Response classification window (§7.2) ────────────────────────────────────
def test_no_messages_in_window_is_ignored():
    res = rt.classify_response(SENT, [], now=SENT + timedelta(hours=49))
    assert res.responded is False
    assert res.response_type == ResponseType.IGNORED.value
    assert res.engagement_score == 0.0


def test_immediate_response():
    msgs = [(SENT + timedelta(minutes=20), "yes it went really well, thank you!")]
    res = rt.classify_response(SENT, msgs)
    assert res.responded is True
    assert res.response_type == ResponseType.IMMEDIATE.value


def test_delayed_response():
    msgs = [(SENT + timedelta(hours=30), "sorry, been busy")]
    res = rt.classify_response(SENT, msgs)
    assert res.responded is True
    assert res.response_type == ResponseType.DELAYED.value


def test_message_outside_window_ignored():
    msgs = [(SENT + timedelta(hours=60), "hey")]
    res = rt.classify_response(SENT, msgs)
    assert res.responded is False


def test_engagement_score_in_range():
    msgs = [(SENT + timedelta(minutes=10), "yes! that went great, thanks for remembering")]
    res = rt.classify_response(SENT, msgs)
    assert 0.0 <= res.engagement_score <= 1.0
    assert res.engagement_score > 0.5      # quick + positive + substantive


# ── Feedback loop to the queue (§7.3) ────────────────────────────────────────




