"""PersonaPacket — who is replying and in what voice (SC-1..SC-3 output, architecture doc §6.4)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .persona_state import PersonaState
from .relationship import RelationshipState
from .voice import VoiceParameters


@dataclass
class PersonaPacket:
    """Read-only governance object the reply brief is built from."""

    persona_state: PersonaState = field(default_factory=PersonaState)
    relationship_state: RelationshipState = field(default_factory=RelationshipState)
    voice_parameters: VoiceParameters = field(default_factory=VoiceParameters)
