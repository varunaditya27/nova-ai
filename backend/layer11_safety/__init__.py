"""Layer 11 — Safety: what comes before everything else in a turn, and what no reply gets past.

    SC-1  ethical_guardrails.py   the last look at a reply: no engineered need, no claimed human feelings
    SC-2  crisis_classifier.py    is this a crisis? word patterns (``crisis_lexicon.py``), then Layer 3's reading
    SC-3  escalation_engine.py    the reply to one, with helplines that only ever come from a fixed list
    SC-4  dependency_monitor.py   is Nova standing in for people? Weekly, and never announced
          safety_record.py        a tamper-evident record that something was acted on, never of what was said

A miss costs the most, so detection leans towards care. Everything else leans the other way: a false alarm
ends the conversation they came for."""

from backend.layer11_safety.crisis_classifier import crisis_kind, evaluate, is_news_of_a_loss
from backend.layer11_safety.dependency_monitor import Month, leaning, tier_directive
from backend.layer11_safety.escalation_engine import crisis_reply
from backend.layer11_safety.ethical_guardrails import asks_if_loved, last_look, says_they_love
from backend.layer11_safety.safety_record import SafetyRecord
from backend.layer11_safety.schemas import CrisisKind, CrisisSignal, CrisisTier, SafetyRecordEntry

__all__ = ["CrisisKind", "CrisisSignal", "CrisisTier", "Month", "SafetyRecord", "SafetyRecordEntry", "crisis_kind",
           "crisis_reply", "evaluate", "is_news_of_a_loss", "asks_if_loved", "says_they_love", "last_look", "leaning", "tier_directive"]
