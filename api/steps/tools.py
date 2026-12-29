"""Layer 8 on the live path: reminders and notes, asked for in ordinary words."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from api.when import parse_when, without_when
from backend.layer8_tools import Answer, Tools, route
from infra.db.tool_action_store import PostgresToolActions

_YES = re.compile(
    r"^\W*(yes|yeah|yep|yup|sure|ok(ay)?|go ahead|do it|please do|haan?|confirm)\b[\w\s,!.]{0,20}$", re.I)
_NO = re.compile(r"^\W*(no|nope|nah|don'?t|cancel( that)?|leave (it|them)|never ?mind|nahi)\b[\w\s,!.]{0,20}$", re.I)
_REMIND_LEAD = re.compile(
    r"^.*?\b(?:remind me(?: (?:to|about|that|of)\b)?"
    r"|(?:ping|nudge|buzz) me|don\'?t let me forget(?: to\b)?"
    r"|(?:set|create|add) (?:me )?(?:a |an )?reminder(?: (?:to|for|about|that)\b)?"
    r"|(?:schedule|book|set up|add|put|create)(?: an?| the)?)\s*", re.IGNORECASE | re.DOTALL)
_NOTE_LEAD = re.compile(
    r"^\W*note\s*:\s*|^.*?\b(?:(?:take|make|save|add|keep) (?:a |this )?note|note(?= that\b)"
    r"|(?:note|jot|write) (?:this |that )?down)"
    r"(?: (?:that|of|to|saying))?\s*[:,-]?\s*", re.IGNORECASE | re.DOTALL)
_WHICH_LEAD = re.compile(r"^.*?\b(?:reminders?|notes?|mark|tick off)\b(?: (?:about|for|to|that says|saying))?\s*", re.I)
_CALENDAR_TAIL = re.compile(r"\s*\b(?:to|on|in) (?:my |the )?calendar\b", re.IGNORECASE)
_A_THING = re.compile(r"(?:my|the|a|an|this|that|our)\b|\w+$", re.IGNORECASE)
_ANSWER_WINDOW = timedelta(minutes=10)


@dataclass
class _Question:
    """Nova asked "when?" and is waiting for the answer to finish setting a reminder."""
    text: str
    asked_at: datetime
    session_id: str
    message_ids: list[str] = field(default_factory=list)         # what they have said about it so far


class LiveTools(Tools):
    question: Optional[_Question] = None


def build_tools(app) -> LiveTools:
    return LiveTools(app.records, PostgresToolActions(app.session_factory, app.default_user_id))


def _once_written(app, ctx, answer: Answer, before: list[str]) -> None:
    """The message has no id until the reply is on record; then what came of it is told where it came from."""
    if answer.action is not None:
        ctx.surfaced.append(lambda: app.tools.came_from(answer.action, [*before, ctx.user_message_id]))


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


def _said(app, ctx, answer: Answer, tool: str, operation: str) -> str:
    """The outcome in Nova's words."""
    if answer.asks_first:
        count = len(app.records.open(tool.rstrip("s")))
        return f"That's all {count} of them gone. Shall I?" if count else f"There are no {tool} to clear."
    if answer.records is None:
        return f"I couldn't find a {tool.rstrip('s')} like that. Ask me to list them and tell me which one."
    if operation == "list":
        if not answer.records:
            return f"No {tool} right now."
        return f"Your {tool}:\n" + "\n".join(
            f"- {r.text}" + (f", {when_words(app, r.due_at, ctx.now)}" if r.due_at else "") for r in answer.records)
    if operation == "clear":
        return f"Done, cleared {len(answer.records)}."
    [record] = answer.records
    if operation == "create" and record.due_at is not None:
        return f"Okay. I'll remind you {when_words(app, record.due_at, ctx.now)}: {record.text}."
    if operation == "create":
        return f"Noted: {record.text}"
    return f"Done, {'ticked off' if operation == 'complete' else 'removed'}: {record.text}"


def _reminder(app, ctx, text: str, before: list[str]) -> str:
    due = parse_when(text, app.clock.local(ctx.now))
    what = without_when(_CALENDAR_TAIL.sub("", _REMIND_LEAD.sub("", text)))
    what = re.sub(r"^(to|about|that) ", "", what).strip()
    answer = app.tools.request("reminders", "create", {"text": what, "due": due}, ctx.now)
    if answer.missing:
        question = app.tools.question = _Question(text, ctx.now, ctx.session_id, before)
        ctx.surfaced.append(lambda: question.message_ids.append(ctx.user_message_id))
        return "Sure. What should I remind you about?" if answer.missing == "text" else \
            f"Sure. When should I remind you {_about(what)}?"
    _once_written(app, ctx, answer, before)
    return _said(app, ctx, answer, "reminders", "create")


def _about(text: str) -> str:
    """"call my mom" is "to call your mom" and "the dentist" is "about the dentist"."""
    yours = re.sub(r"\bmy\b", "your", text, flags=re.IGNORECASE)
    return f"about {yours}" if _A_THING.match(text) else f"to {yours}"


def _answers_question(app, ctx) -> Optional[str]:
    question, app.tools.question = app.tools.question, None
    if question is None or question.session_id != ctx.session_id or ctx.now - question.asked_at > _ANSWER_WINDOW:
        return None
    if _NO.match(ctx.message):
        return "Okay, no reminder."
    has_time = parse_when(question.text, app.clock.local(ctx.now)) is not None
    if not has_time and parse_when(ctx.message, app.clock.local(ctx.now)) is None:
        return None                                  # they moved on; so does Nova
    return _reminder(app, ctx, f"{question.text} {ctx.message}", question.message_ids)


def _answers_confirmation(app, ctx) -> Optional[str]:
    asked = next(((k, w) for k, w in app.tools.waiting(ctx.now).items() if w.session_id == ctx.session_id), None)
    if asked is None:
        return None
    request_id, waiting = asked
    if _YES.match(ctx.message):
        answer = app.tools.confirm(request_id, ctx.now)
        _once_written(app, ctx, answer, [])
        return _said(app, ctx, answer, waiting.tool, waiting.operation)
    app.tools.deny(request_id)
    return "Okay, I'll leave them." if _NO.match(ctx.message) else None


def use(app, ctx) -> Optional[str]:
    """The reply of a tool turn, or None when this is conversation."""
    text = _answers_confirmation(app, ctx) or _answers_question(app, ctx)
    if text is not None:
        return text
    found = route(ctx.message)
    if found is None:
        return None
    if found == ("reminders", "create"):
        return _reminder(app, ctx, ctx.message, [])
    tool, operation = found
    given = {"text": _NOTE_LEAD.sub("", ctx.message).strip()} if operation == "create" else \
        {"which": _WHICH_LEAD.sub("", ctx.message).strip() or ctx.message}
    answer = app.tools.request(tool, operation, given, ctx.now, ctx.session_id)
    if answer.missing:
        return "What should I write down?" if operation == "create" else f"Which {tool.rstrip('s')}?"
    _once_written(app, ctx, answer, [])
    return _said(app, ctx, answer, tool, operation)
