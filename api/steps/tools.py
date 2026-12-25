"""Layer 8 on the live path: reminders and notes, asked for in ordinary words."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from api.when import parse_when, without_when
from backend.layer8_tools import NotesPlugin, RemindersPlugin, ToolManager, ToolOutcome, route
from infra.db.action_recorder import PostgresActionRecorder

_YES = re.compile(
    r"^\W*(yes|yeah|yep|yup|sure|ok(ay)?|go ahead|do it|please do|haan?|confirm)\b[\w\s,!.]{0,20}$", re.I)
_NO = re.compile(r"^\W*(no|nope|nah|don'?t|cancel( that)?|leave (it|them)|never ?mind|nahi)\b[\w\s,!.]{0,20}$", re.I)
_REMIND_LEAD = re.compile(
    r"^.*?\b(?:remind me(?: (?:to|about|that|of))?|(?:set|create|add) (?:me )?(?:a |an )?reminder(?: (?:to|for|about|that))?"
    r"|(?:schedule|book|set up|add|put|create)(?: an?| the)?)\s*", re.IGNORECASE | re.DOTALL)
_NOTE_LEAD = re.compile(
    r"^.*?\b(?:(?:take|make|save|add|keep) (?:a |this )?note|(?:note|jot|write) (?:this |that )?down)"
    r"(?: (?:that|of|to|saying))?\s*[:,-]?\s*", re.IGNORECASE | re.DOTALL)
_WHICH_LEAD = re.compile(r"^.*?\b(?:reminders?|notes?|mark|tick off)\b(?: (?:about|for|to|that says|saying))?\s*", re.I)
_CALENDAR_TAIL = re.compile(r"\s*\b(?:to|on|in) (?:my |the )?calendar\b", re.IGNORECASE)
_ANSWER_WINDOW = timedelta(minutes=10)


@dataclass
class _Question:
    """Nova asked "when?" and is waiting for the answer to finish setting a reminder."""
    text: str
    asked_at: datetime
    session_id: str


class NovaTools(ToolManager):
    question: Optional[_Question] = None


def build_tool_manager(app) -> NovaTools:
    manager = NovaTools(recorder=PostgresActionRecorder(app.session_factory, app.default_user_id))
    manager.register_plugin(RemindersPlugin(app.records))
    manager.register_plugin(NotesPlugin(app.records))
    return manager


def when_words(app, due: datetime, now: datetime) -> str:
    """"tomorrow at 9:00 am", "on Monday at 6:30 pm"."""
    local, today = app.clock.local(due), app.clock.today(now)
    clock = f"{local:%I:%M %p}".lstrip("0").lower()
    days = (local.date() - today).days
    if days == 0:
        return f"today at {clock}"
    if days == 1:
        return f"tomorrow at {clock}"
    return f"on {local:%A} at {clock}" if days < 7 else f"on {local.day} {local:%B} at {clock}"


def _said(app, ctx, out, tool: str, operation: str) -> str:
    """The outcome in Nova's words."""
    if out.confirmation_request is not None:
        count = len(app.records.open(tool.rstrip("s")))
        return f"That's all {count} of them gone. Shall I?" if count else f"There are no {tool} to clear."
    result = out.result
    if result.outcome != ToolOutcome.SUCCESS.value:
        return f"I couldn't find a {tool.rstrip('s')} like that. Ask me to list them and tell me which one."
    if operation == "list":
        if not result.data:
            return f"No {tool} right now."
        return f"Your {tool}:\n" + "\n".join(
            f"- {r.text}" + (f", {when_words(app, r.due_at, ctx.now)}" if r.due_at else "") for r in result.data)
    if operation == "create" and tool == "reminders":
        return f"Okay. I'll remind you {when_words(app, result.data.due_at, ctx.now)}: {result.data.text}."
    if operation == "create":
        return f"Noted: {result.data.text}"
    if operation == "clear":
        return f"Done, cleared {len(result.data)}."
    return f"Done, {'ticked off' if operation == 'complete' else 'removed'}: {result.data.text}"


def _reminder(app, ctx, text: str) -> str:
    local_now = app.clock.local(ctx.now)
    due = parse_when(text, local_now)
    what = without_when(_CALENDAR_TAIL.sub("", _REMIND_LEAD.sub("", text)))
    what = re.sub(r"^(to|about|that) ", "", what).strip()
    out = app.tool_manager.request("reminders", "create", {"text": what, "due": due, "now": ctx.now},
                                   user_id=ctx.user_id, session_id=ctx.session_id)
    if out.missing_parameter is not None:
        app.tool_manager.question = _Question(text, ctx.now, ctx.session_id)
        return "Sure. What should I remind you about?" if out.missing_parameter == "text" else \
            f"Sure. When should I remind you about {_yours(what)}?"
    return _said(app, ctx, out, "reminders", "create")


def _yours(text: str) -> str:
    """"call my mom" said back to them is "call your mom"."""
    return re.sub(r"\bmy\b", "your", text, flags=re.IGNORECASE)


def _answers_question(app, ctx) -> Optional[str]:
    question, app.tool_manager.question = app.tool_manager.question, None
    if question is None or question.session_id != ctx.session_id or ctx.now - question.asked_at > _ANSWER_WINDOW:
        return None
    if _NO.match(ctx.message):
        return "Okay, no reminder."
    has_time = parse_when(question.text, app.clock.local(ctx.now)) is not None
    if not has_time and parse_when(ctx.message, app.clock.local(ctx.now)) is None:
        return None                                  # they moved on; so does Nova
    return _reminder(app, ctx, f"{question.text} {ctx.message}")


def _answers_confirmation(app, ctx) -> Optional[str]:
    waiting = app.tool_manager.pending(ctx.user_id, ctx.now)
    asked = next((k for k, p in waiting.items() if p.session_id == ctx.session_id), None)
    if asked is None:
        return None
    if _YES.match(ctx.message):
        return _said(app, ctx, app.tool_manager.confirm_action(asked, ctx.user_id),
                     waiting[asked].tool_name, waiting[asked].operation)
    app.tool_manager.deny_action(asked, ctx.user_id)
    return "Okay, I'll leave them." if _NO.match(ctx.message) else None


def use(app, ctx) -> Optional[str]:
    """The reply of a tool turn, or None when this is conversation."""
    text = _answers_confirmation(app, ctx) or _answers_question(app, ctx)
    if text is not None:
        return text
    found = route(ctx.message)
    if found is None:
        return None
    tool, operation = found
    if found == ("reminders", "create"):
        return _reminder(app, ctx, ctx.message)
    parameters = {"now": ctx.now}
    if operation == "create":
        parameters["text"] = _NOTE_LEAD.sub("", ctx.message).strip()
    elif operation in ("complete", "delete"):
        parameters["which"] = _WHICH_LEAD.sub("", ctx.message).strip()
    out = app.tool_manager.request(tool, operation, parameters, user_id=ctx.user_id, session_id=ctx.session_id)
    if out.missing_parameter is not None:
        return "What should I write down?" if operation == "create" else f"Which {tool.rstrip('s')}?"
    return _said(app, ctx, out, tool, operation)
