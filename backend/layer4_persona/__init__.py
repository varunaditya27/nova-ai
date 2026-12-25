"""Layer 4 — Persona, Personality & Response Generation.

Core question: *who is responding, and how?* Layer 4 turns every upstream signal into one reply.

    Persona Engine (SC-1..SC-4)
        SC-1  persona_resolver.resolve_persona_state
        SC-2  relationship_manager.compute_relationship_state
        SC-3  tone_calibrator.calibrate_voice
        SC-4  drift_detector.identity_directives
    Reply Brief  (SC-5)  reply_brief.ReplyBrief / build_system_prompt
    Reply Writer (SC-6)  reply_writer.write_reply — one model call + a deterministic polish

Design invariants honored here:
- Relationship depth is a behavioral gate, not a preference (§14.3).
- Voice parameters translate numbers into language; no raw scores reach the LLM (§14.4).
- A reply is written once, with everything it needs in front of it (§14.2, revised 2026-12-25:
  the draft-then-refine pair measured slower and worse on the shipped 7B model).
"""

from backend.layer4_persona.drift_detector import identity_directives
from backend.layer4_persona.persona_resolver import (
    CORE_IDENTITY_ANCHORS,
    resolve_persona_state,
)
from backend.layer4_persona.relationship_manager import (
    compute_relationship_state,
    compute_session_delta,
    stage_for_sessions,
    update_tie_strength,
)
from backend.layer4_persona.reply_brief import ReplyBrief, build_system_prompt
from backend.layer4_persona.reply_writer import polish, write_reply
from backend.layer4_persona.schemas import (
    PersonaPacket,
    PersonaState,
    RelationshipState,
    VoiceParameters,
)
from backend.layer4_persona.tone_calibrator import calibrate_voice

__all__ = [
    "CORE_IDENTITY_ANCHORS", "PersonaPacket", "PersonaState", "RelationshipState", "ReplyBrief",
    "VoiceParameters", "build_system_prompt", "calibrate_voice", "compute_relationship_state",
    "compute_session_delta", "identity_directives", "polish", "resolve_persona_state",
    "stage_for_sessions", "update_tie_strength", "write_reply",
]
