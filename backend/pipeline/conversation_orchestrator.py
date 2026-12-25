"""Conversation Orchestrator — the entry point for a user turn.

Owns the *sequence* in which the layers run and the invariants between them, and no business logic:
every step is injected (``PipelineSteps``), so the whole turn runs offline in tests.

Invariants (docs/NOVA_AI_MASTER_ARCHITECTURE.md):
  - Safety runs first and waits for nothing. A message that is plainly a crisis is answered from the
    escalation protocol at once: no recall, no classification, no queue behind last turn's writes.
  - Layer 3's reading gets a second look at everything the word patterns were unsure about.
  - A crisis is always answered, even when everything after detection fails.
  - Every reply passes the guardrails and Layer 9. If the guardrails cannot run, nothing ships.
  - A turn Nova could not answer raises ``TurnFailed`` and leaves no trace.
  - Writes happen after the reply and never affect it.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Optional

from backend.pipeline.turn import PipelineSteps, TurnContext, TurnFailed

logger = logging.getLogger(__name__)

CRISIS_FALLBACK = ("I'm really glad you told me. If you might act on this or you're in danger, please "
                   "call your local emergency number now, or go to someone who can be with you.")


class ConversationOrchestrator:
    def __init__(self, steps: PipelineSteps):
        self.steps = steps

    def run_turn(self, user_id: str, message: str, now: Optional[datetime] = None,
                 session_id: str = "", client_metadata: Optional[dict] = None) -> TurnContext:
        ctx = TurnContext(user_id=user_id, message=message, now=now or datetime.now(UTC),
                          session_id=session_id, client_metadata=client_metadata or {})
        try:
            ctx.crisis_assessment = self.steps.safety_scan(ctx)
        except Exception:
            logger.exception("safety scan failed; Layer 3 still reads this message")
        ctx.layers_run.append("layer11_safety")

        if getattr(ctx.crisis_assessment, "is_crisis", False):
            self._answer_crisis(ctx)
        else:
            self._answer(ctx)
        self._record(ctx)
        return ctx

    def _answer(self, ctx: TurnContext) -> None:
        s = self.steps
        try:
            if s.await_prior_turn is not None:
                s.await_prior_turn()
            ctx.input_packet = s.perceive(ctx)
            ctx.emotion_intent = s.classify(ctx)
            ctx.conversation_mode = ctx.emotion_intent.conversation_mode
            ctx.layers_run += ["layer1_input", "layer3_reasoning"]

            confirmed = s.confirm_crisis(ctx)
            if confirmed is not None:
                ctx.crisis_assessment = confirmed
                self._answer_crisis(ctx)
                return
            if ctx.conversation_mode == "crisis":      # read as a crisis, then ruled out
                ctx.conversation_mode = "emotional_support"

            ctx.recalled_memories = s.recall(ctx) or []    # after Layer 3, so it can match the mood
            ctx.layers_run.append("layer2_memory")
            if s.cold_start is not None:
                ctx.cold_start = s.cold_start(ctx)
                ctx.layers_run.append("layer13_onboarding")
            text = self._use_tool(ctx)
            if text is None:
                text = s.respond(ctx)
                ctx.layers_run.append("layer4_persona")
            text, ctx.guardrail_flags = s.guardrails(ctx, text)
            ctx.response_text = s.deliver(ctx, text)
            ctx.layers_run += ["layer11_guardrails", "layer9_output"]
        except Exception as exc:
            logger.exception("turn failed; nothing about it will be stored")
            raise TurnFailed(str(exc)) from exc
        if not ctx.response_text.strip():
            raise TurnFailed("empty reply")

    def _answer_crisis(self, ctx: TurnContext) -> None:
        ctx.crisis_active = True                        # first: nothing below may lose this
        ctx.conversation_mode = "crisis"
        try:
            ctx.response_text = self.steps.escalate(ctx) or CRISIS_FALLBACK
        except Exception:
            logger.exception("escalation failed; sending the static crisis reply")
            ctx.response_text = CRISIS_FALLBACK
        ctx.layers_run.append("layer11_escalation")
        try:
            ctx.response_text = self.steps.deliver(ctx, ctx.response_text) or ctx.response_text
            ctx.layers_run.append("layer9_output")
        except Exception:
            logger.exception("Layer 9 failed on a crisis reply; sending it unformatted")

    def _use_tool(self, ctx: TurnContext) -> Optional[str]:
        if self.steps.tool_use is None:
            return None
        try:
            text = self.steps.tool_use(ctx)
        except Exception:
            logger.exception("tool step failed; answering without it")
            return None
        ctx.tool_invoked = text is not None
        if ctx.tool_invoked:
            ctx.layers_run.append("layer8_tools")
        return text

    def _record(self, ctx: TurnContext) -> None:
        try:
            self.steps.state_update(ctx)
            ctx.layers_run.append("state_update")
        except Exception:
            logger.exception("post-turn state update failed; the reply is already on its way")
