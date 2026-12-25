"""Tests for SC-4 identity memory: update threshold + belief update (architecture doc §6.3, §6.4)."""

import math
from uuid import uuid4

from backend.layer2_memory import identity
from backend.layer2_memory.schemas import (
    IdentityCategory,
    IdentityContradiction,
    IdentityMemory,
)


def test_update_threshold_formula():
    # threshold(centrality) = 0.5 * (1 + centrality²)
    assert math.isclose(identity.update_threshold(0.2), 0.52, rel_tol=1e-9)
    assert math.isclose(identity.update_threshold(0.5), 0.625, rel_tol=1e-9)
    assert math.isclose(identity.update_threshold(0.9), 0.905, rel_tol=1e-9)
    assert identity.update_threshold(1.0) == 1.0


def _belief(centrality=0.2, immutable=False):
    return IdentityMemory(
        belief_id=uuid4(), category=IdentityCategory.OPINION,
        statement="Nova prefers concise answers", centrality=centrality,
        update_threshold=identity.update_threshold(centrality), is_immutable=immutable,
    )


def _contradiction(belief, strength):
    return IdentityContradiction(belief_id=belief.belief_id,
                                 evidence_summary="user wanted detailed answers",
                                 contradiction_score=strength, strength=strength)
















class _StubLLM:
    def __init__(self, response):
        self._response = response
    def complete(self, prompt, *, system=None, temperature=None, max_tokens=None):
        return self._response




def test_detect_identity_contradictions_excludes_immutable_beliefs_from_the_prompt():
    immutable = _belief(centrality=1.0, immutable=True)
    calls = []

    class RecordingLLM:
        def complete(self, prompt, **k):
            calls.append(prompt)
            return "[]"

    identity.detect_identity_contradictions(RecordingLLM(), "hello", [immutable], session_id=uuid4())
    assert calls == []   # no candidates -> no LLM call at all




