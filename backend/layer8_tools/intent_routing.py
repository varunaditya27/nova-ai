"""SC-1 — which tool, if any, a message asks for.

A tool fires only on a *request addressed to Nova* — an imperative or a "can you …" opener — never on
a bare keyword: "my meeting stresses me out" or "that song reminded me of my dad" are conversation,
and hijacking them into a form would derail exactly the moments that matter.
"""

from __future__ import annotations

import re
from typing import Optional

_OPENER = (r"^\W*(?:(?:actually|also|and|oh|wait|ok|okay)\W+)*(?:(?:hey |hi |ok |okay )?nova\W+)?"
           r"(?:(?:i need|i want|i'd like|i would like) you to |(?:can|could|would|will) you )?(?:please |pls )?")
_REMINDER = r"(?:my |the |that |this |all |every |any )*(?:my )?reminders?\b"
_NAMED = rf"(?:(?:my|the|that) (?:[\w'-]+ ){{1,3}}reminders?\b|{_REMINDER})"      # "cancel the licence reminder"
_NOTE = r"(?:my |the |that |this |all |every |any )*(?:my )?notes?\b"


def _ask(pattern: str) -> re.Pattern:
    return re.compile(_OPENER + pattern, re.IGNORECASE)


_RULES = [
    (_ask(r"(?:clear|delete|cancel|remove) all (?:my )?reminders\b"), "reminders", "clear"),
    (_ask(r"(?:clear|delete|remove) all (?:my )?notes\b"), "notes", "clear"),
    (_ask(rf"(?:cancel|delete|remove|drop|forget) {_NAMED}"), "reminders", "delete"),
    (_ask(rf"(?:delete|remove) {_NOTE}"), "notes", "delete"),
    (_ask(rf"(?:show|list|what are|what're|read|tell me|do i have) {_REMINDER}"), "reminders", "list"),
    (re.compile(r"^\W*what (?:are my|do i have for) reminders\b|^\W*any reminders\b", re.I), "reminders", "list"),
    (_ask(rf"(?:show|list|what are|what're|read|tell me) (?:me )?{_NOTE}"), "notes", "list"),
    (_ask(r"(?:mark|tick off) .*\b(?:done|off|complete)\b"), "reminders", "complete"),
    (re.compile(r"\bremind me (?:to|about|that|of|at|in|on|tomorrow|tonight|next|every)\b|"
                r"\b(?:set|create|add) (?:me )?(?:a |an )?reminder\b", re.I), "reminders", "create"),
    (_ask(r"(?:schedule|book|set up|add|put|create)\b.*\b(?:calendar|meeting|appointment|event|call)\b"),
     "reminders", "create"),
    (_ask(r"(?:take|make|save|add|keep) (?:a |this )?note\b|" + _OPENER[1:] +
          r"(?:note (?:that\b|(?:this |that )?down)|(?:jot|write) (?:this |that )?down)\b"), "notes", "create"),
]


def route(message: str) -> Optional[tuple[str, str]]:
    """``(tool, operation)``, or None for conversation."""
    text = (message or "").replace("’", "'")
    return next(((tool, op) for pattern, tool, op in _RULES if pattern.search(text)), None)
