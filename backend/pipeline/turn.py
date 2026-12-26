"""The data one conversation turn carries through the pipeline."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


class TurnFailed(RuntimeError):
    """Nova could not answer (the model is down, slow or broken). Nothing about the turn is stored,
    and the caller says so plainly: a canned line saved as her reply reads as her not listening."""


@dataclass
class TurnContext:
    user_id: str
    message: str
    now: datetime
    session_id: str = ""
    client_metadata: dict = field(default_factory=dict)      # what the browser noticed about the typing
    # Layer 11
    crisis_assessment: Any = None                            # CrisisSignal | None
    crisis_active: bool = False
    # Layers 1-3
    vulnerability: float = 0.0                               # Layer 1: how the message was written
    noticed: str = ""                                        # what is unusual about when or how it came, in words
    answers_outreach: bool = False                           # Nova wrote last, unprompted
    recalled_memories: list = field(default_factory=list)    # ScoredMemory, for the brief and echoes
    kept: list = field(default_factory=list)                 # notes and reminders this comes round to, in words
    looking_back: list = field(default_factory=list)         # lines answering "how was my October?", "what did I say"
    emotion_intent: Any = None
    conversation_mode: str = "casual"
    # Layers 13, 8, 4, 5
    cold_start: Any = None                                   # ColdStartDirectives | None
    tool_invoked: bool = False
    relationship: Any = None                                 # RelationshipState
    response_text: str = ""
    # What the post-turn writers need to close the loop on
    surfaced: list = field(default_factory=list)             # callables run once the reply is delivered
    user_message_id: Optional[str] = None
    nova_message_id: Optional[str] = None
    until_row: Optional[int] = None                          # a turn read again later: the conversation up to here
    layers_run: list = field(default_factory=list)


@dataclass
class PipelineSteps:
    """Injected layer entry points. The orchestrator owns their order and nothing else."""

    safety_scan: Callable        # L11 SC-2 (ctx) -> CrisisSignal; runs first, on the bare message
    perceive: Callable           # L1  (ctx) -> None: when and how it was written, onto the context
    recall: Callable             # L2  (ctx) -> list[ScoredMemory]
    classify: Callable           # L3  (ctx) -> EmotionIntentPacket
    confirm_crisis: Callable     # L11 (ctx) -> CrisisSignal | None, with Layer 3's reading in hand
    escalate: Callable           # L11 SC-3 (ctx) -> str
    respond: Callable            # L4  (ctx) -> str
    guardrails: Callable         # L11 SC-1 (ctx, text) -> text
    deliver: Callable            # L9  (ctx, text) -> text
    state_update: Callable       # (ctx) -> None: the transcript now, everything slow later
    cold_start: Optional[Callable] = None       # L13 (ctx) -> directives | None
    tool_use: Optional[Callable] = None         # L8  (ctx) -> str | None
    await_prior_turn: Optional[Callable] = None  # () -> None; the last turn's writes have landed
