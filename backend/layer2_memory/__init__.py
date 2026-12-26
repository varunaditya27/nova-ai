"""Layer 2 — Cognition & Memory.

The cognitive core of NovaAI. Memory is not storage — it is a dynamic signal with strength,
decay, emotional resonance, and competitive selection.

  * Keeping    — ``keeper`` reads each turn once and notes what is worth keeping; ``facts`` and
                 ``world_model`` give those notes a life cycle
  * Recalling  — ``arbiter`` picks the few moments a message brings to mind
  * Forgetting — ``forgetting_engine`` fades and consolidates; ``memory_strength`` is its model
  * Self       — ``identity``: Nova's own beliefs and how they change
  * Trust      — ``audit``: why a memory exists, changed or went

Everything here is pure. Persistence is ``infra/db/memory_store.py``; wiring is ``api/``.
"""

from .arbiter import recall_memories
from .audit import AuditEvent, AuditEventType, compute_event_hash
from .embedding import DeterministicEmbedder, Embedder, cosine_similarity
from .facts import SAME_SUBJECT, end, facts_for, in_words, new_fact, remember_before, reword, same_subject, worth_comparing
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
from .world_model import (
    current_situations,
    current_stressors,
    end_situation,
    note_situation,
    note_support,
    situations_during,
)

__all__ = [
    "AuditEvent", "AuditEventType", "DeterministicEmbedder", "Embedder", "KeeperNotes", "SAME_SUBJECT",
    "apply_identity_update", "cluster_detection", "compute_event_hash",
    "cosine_similarity", "current_situations", "current_stressors", "decay_rate", "decay_sweep",
    "decayed_strength", "default_identity_beliefs", "detect_identity_contradictions",
    "end", "end_situation", "extract_semantic_memory", "facts_for",
    "has_faded", "in_words", "new_fact", "note_situation", "note_support", "read_turn",
    "recall_memories", "reinforce", "remember_before", "reword", "same_subject",
    "should_trigger_fce", "situations_during", "update_threshold",
    "worth_comparing",
]
