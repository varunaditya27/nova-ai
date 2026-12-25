"""SC: Tool Manager (architecture doc §5) — validates, gates, runs and records one tool request.

The manager never performs actions itself; it routes to plugins through the uniform ``ToolPlugin``
interface. What the user meant (which tool, which parameters) is decided before this, in
``intent_routing.py`` and ``api/steps/tools.py``.

Security model (§5.1):
- **Confirmation is a bound, single-use token, not a boolean.** A SOFT/HARD action comes back as a
  ``ConfirmationRequest``; the exact action it was issued for is kept here and is the only thing that
  token can run. Confirming consumes it.
- **Undo enforces ownership.** ``undo_action`` refuses to reverse an action owned by another user.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Optional

from backend.layer8_tools import confirmation_gate
from backend.layer8_tools.action_recorder import ActionRecorder
from backend.layer8_tools.pending_confirmation import Pending
from backend.layer8_tools.plugins.base_plugin import ToolPlugin
from backend.layer8_tools.schemas import ToolOutcome, ToolResult, ToolUseOutput

_ASSENT_LASTS = timedelta(minutes=15)


class ToolManager:
    def __init__(self, recorder: Optional[ActionRecorder] = None) -> None:
        self.recorder = recorder or ActionRecorder()
        self._plugins: dict[str, ToolPlugin] = {}
        self._pending: dict[str, Pending] = {}   # request_id → the one action it can run

    def register_plugin(self, plugin: ToolPlugin) -> None:
        self._plugins[plugin.name] = plugin

    def get_plugin(self, tool_name: str) -> Optional[ToolPlugin]:
        return self._plugins.get(tool_name)

    def request(self, tool_name: str, operation: str, parameters: dict, *, user_id: str,
                session_id: Optional[str] = None) -> ToolUseOutput:
        """Run it, ask for the user's assent first, or say what is missing."""
        plugin = self._plugins[tool_name]
        capability = plugin.capability_for(operation)
        missing = [p for p in capability.required_params if parameters.get(p) in (None, "")]
        if missing:
            return ToolUseOutput(missing_parameter=missing[0])
        tier = confirmation_gate.compute_confirmation_tier(
            capability.action_type, reversible=capability.reversible,
            external_impact=capability.external_impact, risk_level=capability.risk_level,
            base_tier=capability.default_tier)
        if confirmation_gate.requires_user_confirmation(tier):
            asked = confirmation_gate.get_confirmation_request(
                tool_name, capability.action_type, capability.description, tier,
                capability.risk_level, capability.reversible, parameters)
            self._pending[asked.request_id] = Pending(
                tool_name=tool_name, operation=operation, parameters=parameters,
                action_type=capability.action_type, description=capability.description, tier=tier,
                reversible=capability.reversible, user_id=user_id, session_id=session_id)
            return ToolUseOutput(confirmation_request=asked)
        result, record = self._execute(plugin, operation, parameters, capability.action_type, user_id, session_id)
        return ToolUseOutput(tool_invoked=True, result=result, action_record=record)

    # ── Assent ────────────────────────────────────────────────────────────────
    def pending(self, user_id: str, now: Optional[datetime] = None) -> dict[str, Pending]:
        """Requests still waiting for this user's yes; an old question is not a standing one."""
        now = now or datetime.now(UTC)
        self._pending = {k: p for k, p in self._pending.items() if now - p.asked_at < _ASSENT_LASTS}
        return {k: p for k, p in self._pending.items() if p.user_id == user_id}

    def confirm_action(self, request_id: str, user_id: str) -> ToolUseOutput:
        """Run the action a token was issued for. Unknown, used, expired or someone else's: nothing."""
        asked = self.pending(user_id).get(request_id)
        if asked is None:
            return ToolUseOutput()
        del self._pending[request_id]
        result, record = self._execute(self._plugins[asked.tool_name], asked.operation, asked.parameters,
                                       asked.action_type, user_id, asked.session_id)
        return ToolUseOutput(tool_invoked=True, result=result, action_record=record)

    def deny_action(self, request_id: str, user_id: str) -> bool:
        return request_id in self.pending(user_id) and self._pending.pop(request_id) is not None

    def _execute(self, plugin, operation, parameters, action_type, user_id, session_id):
        try:
            result = plugin.execute(operation, parameters)
        except Exception as exc:                    # a broken tool must not cost the user their reply
            result = ToolResult(plugin.name, operation, ToolOutcome.FAILURE.value, error_message=str(exc))
        record = self.recorder.record_from_result(
            result, action_type=action_type, parameters=parameters, user_id=user_id, user_session_id=session_id)
        return result, record

    # ── Undo ──────────────────────────────────────────────────────────────────
    def undo_action(self, action_id: str, user_id: str) -> bool:
        record = next((r for r in self.recorder.get_action_history() if r.action_id == action_id), None)
        if (record is None or not record.undoable or record.undone or not record.undo_token
                or record.user_id != user_id):
            return False
        plugin = self.get_plugin(record.tool_name)
        if plugin is None or not plugin.undo(record.undo_token):
            return False
        self.recorder.mark_undone(action_id)
        return True
