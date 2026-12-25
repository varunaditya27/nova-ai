"""Layer 2 — Cognition & Memory.

The cognitive core of NovaAI. Memory is not storage — it is a dynamic signal with strength,
decay, emotional resonance, and competitive selection (architecture doc §1).

  * Keeping    — ``keeper`` reads each turn once and notes what is worth keeping; ``facts`` and
                 ``world_model`` give those notes a life cycle
  * Recalling  — ``arbiter`` scores (``recall_scorer``), gates (``context_gate``) and selects
                 (``competitive_recall``) the few memories that come to mind
  * Forgetting — ``forgetting_engine`` fades and consolidates; ``memory_strength`` is its model
  * Self       — ``identity``: Nova's own beliefs and how they change
  * Trust      — ``audit_trail``: why a memory exists, changed or went

Everything here is pure. Persistence is ``infra/db/memory_store.py``; wiring is ``api/``.
"""

from .arbiter import recall_memories
from .audit_trail import AuditTrail, compute_event_hash
from .competitive_recall import effective_score, select_recall
from .context_gate import gate_value, memory_gate_kind
from .embedding import DeterministicEmbedder, Embedder, cosine_similarity
from .facts import facts_for, new_fact, retire, reword, same_subject
from .forgetting_engine import (
    cluster_detection,
    decay_sweep,
    extract_semantic_memory,
    should_trigger_fce,
)
from .identity import apply_identity_update, detect_identity_contradictions, update_threshold
from .identity_seed import default_identity_beliefs
from .keeper import KeeperNotes, read_turn
from .memory_strength import decay_rate, decayed_strength, has_faded, reinforce
from .recall_scorer import DEFAULT_WEIGHTS, RecallWeights, score_memory
from .world_model import (
    current_situations,
    current_stressors,
    end_situation,
    note_situation,
    note_support,
)

__all__ = [
    "AuditTrail", "DEFAULT_WEIGHTS", "DeterministicEmbedder", "Embedder", "KeeperNotes",
    "RecallWeights", "apply_identity_update", "cluster_detection", "compute_event_hash",
    "cosine_similarity", "current_situations", "current_stressors", "decay_rate", "decay_sweep",
    "decayed_strength", "default_identity_beliefs", "detect_identity_contradictions",
    "effective_score", "end_situation", "extract_semantic_memory", "facts_for", "gate_value",
    "has_faded", "memory_gate_kind", "new_fact", "note_situation", "note_support", "read_turn",
    "recall_memories", "reinforce", "retire", "reword", "same_subject", "score_memory",
    "select_recall", "should_trigger_fce", "update_threshold",
]
