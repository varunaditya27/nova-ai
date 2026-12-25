"""Nova's beliefs about herself: hard to change, and changed for good reasons only."""
import json
from datetime import UTC, datetime

import pytest

from backend.layer2_memory import (
    apply_identity_update,
    default_identity_beliefs,
    detect_identity_contradictions,
    update_threshold,
)
from backend.layer2_memory.schemas import IdentityContradiction, IdentityMemory

NOW = datetime(2026, 12, 21, tzinfo=UTC)


def push(belief, strength, becomes="Nova is patient"):
    return apply_identity_update(belief, IdentityContradiction(belief.belief_id, "they said so", strength), now=NOW,
                                 generate_fn=lambda b, c: becomes)


def test_the_more_central_the_harder_to_change():
    assert update_threshold(0.0) == 0.5 and update_threshold(1.0) == 1.0 and update_threshold(0.7) == pytest.approx(0.745)


def test_reasons_add_up_and_what_she_used_to_think_is_kept():
    belief = IdentityMemory(statement="Nova is hasty", centrality=0.7)
    assert not push(belief, 0.4) and belief.statement == "Nova is hasty"
    assert push(belief, 0.4) and belief.statement == "Nova is patient"
    assert [e.prior_statement for e in belief.update_history] == ["Nova is hasty"] and belief.doubts == []


def test_a_reason_that_changes_no_words_still_counts():
    belief = IdentityMemory(statement="Nova is hasty", centrality=0.0)
    assert not push(belief, 0.6, becomes="Nova is hasty") and belief.doubts == [0.6]


def test_the_safety_policies_never_change():
    fixed = [b for b in default_identity_beliefs() if b.is_immutable]
    assert len(fixed) == 5 and not any(push(b, 1.0) for b in fixed)


def test_only_beliefs_that_may_change_are_asked_about():
    beliefs, seen = default_identity_beliefs(), {}

    def model(_system, _history, prompt):
        seen["prompt"] = prompt
        return json.dumps({"contradictions": [{"id": "B1", "score": 0.8, "reason": "too soft"}, {"id": "B9", "score": 1},
                                              {"id": "B2", "score": 0.05}, {"id": "B3", "score": "high"}]})
    found = detect_identity_contradictions(model, "you always agree with me", beliefs)
    assert [c.evidence_summary for c in found] == ["too soft"] and "sexualizes" not in seen["prompt"]
    assert detect_identity_contradictions(model, "hi", [b for b in beliefs if b.is_immutable]) == []
