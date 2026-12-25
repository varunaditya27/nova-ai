"""Tests for SC-4 Accountability Response Modifier (architecture doc §6)."""

from datetime import datetime, timedelta

from backend.layer3_reasoning.schemas import EmotionClassification
from backend.layer7_goals import accountability_modifier as am
from backend.layer7_goals.schemas import (
    Goal,
    GoalStatus,
    ProgressSignalClassification,
    ProgressSignalType,
    RelevantGoal,
)

NOW = datetime(2026, 6, 28)


def _rg(title="Run a marathon", status=GoalStatus.ACTIVE.value, score=0.7, momentum=0.5):
    goal = Goal(title=title, status=status, momentum_score=momentum,
                created_at=NOW - timedelta(days=60))
    return RelevantGoal(goal=goal, relevance_score=score)


def _emotion(valence=0.0):
    return EmotionClassification(valence=valence)


def _decide(goals, signal=None, valence=0.0, mode="goal_planning", stage="developing"):
    return am.decide_goal_reference(goals, signal, _emotion(valence), mode, stage)


def _sig(stype):
    return ProgressSignalClassification(signal_type=stype, confidence=0.8, evidence="...")


# ── Hard blocks (§6.3 / §6.4) ────────────────────────────────────────────────
def test_crisis_mode_never_references_goal():
    pkt = _decide([_rg()], signal=_sig(ProgressSignalType.COMPLETED.value), mode="crisis")
    assert pkt.should_reference_goal is False


def test_casual_mode_never_references_goal():
    pkt = _decide([_rg()], signal=_sig(ProgressSignalType.PROGRESS_POSITIVE.value), mode="casual")
    assert pkt.should_reference_goal is False


def test_new_relationship_never_references_goal():
    pkt = _decide([_rg()], signal=_sig(ProgressSignalType.COMPLETED.value), stage="new")
    assert pkt.should_reference_goal is False


def test_no_relevant_goals_no_reference():
    pkt = _decide([], signal=_sig(ProgressSignalType.COMPLETED.value))
    assert pkt.should_reference_goal is False


# ── Reference cases (§6.3) ───────────────────────────────────────────────────












# ── Single-goal rule (§6.4) ──────────────────────────────────────────────────
