"""Layer 8 — Tool Use & Actions.

When the user asks Nova to *do* something: which tool (``intent_routing``) → is anything missing and
does it need a yes (``tool_manager``, ``confirmation_gate``) → run it (``plugins/``) → record it
(``action_recorder``). An action layer, not a safety layer: crisis detection lives in Layer 11.

What Nova can do is what works offline, on this machine: reminders she actually says out loud, and
notes. Email, web search and an external calendar were in-memory stand-ins that reported success
("1 free slot", "0 result(s)"); they come back when a real backend does (docs/POLISH_BACKLOG.md).

Design commitments:
- A sweeping action needs an explicit yes, held as a bound, single-use, expiring token.
- Every action is recorded and can be undone, across restarts. Removing keeps the row.
- A plugin's declared tier is the baseline; intrinsic floors (irreversible + external, high risk)
  sit above it and can only raise it.
"""

from backend.layer8_tools.action_recorder import ActionRecorder
from backend.layer8_tools.confirmation_gate import (
    ACTION_TIER_BASE,
    compute_confirmation_tier,
    get_confirmation_request,
    requires_user_confirmation,
)
from backend.layer8_tools.intent_routing import route
from backend.layer8_tools.plugins.base_plugin import ToolPlugin
from backend.layer8_tools.plugins.record_plugin import NotesPlugin, RemindersPlugin
from backend.layer8_tools.records import InMemoryRecords, Records, ToolRecord
from backend.layer8_tools.schemas import (
    ActionRecord,
    ActionType,
    Capability,
    ConfirmationRequest,
    ConfirmationTier,
    RiskLevel,
    ToolOutcome,
    ToolResult,
    ToolUseOutput,
)
from backend.layer8_tools.tool_manager import ToolManager

__all__ = [
    "ACTION_TIER_BASE", "ActionRecord", "ActionRecorder", "ActionType", "Capability",
    "ConfirmationRequest", "ConfirmationTier", "InMemoryRecords", "NotesPlugin", "Records",
    "RemindersPlugin", "RiskLevel", "ToolManager", "ToolOutcome", "ToolPlugin", "ToolRecord",
    "ToolResult", "ToolUseOutput", "compute_confirmation_tier",
    "get_confirmation_request", "requires_user_confirmation", "route",
]
