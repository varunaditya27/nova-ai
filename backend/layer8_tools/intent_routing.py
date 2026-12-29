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
    # "remind me of my dad" and "remind me what i said" ask for something else.
    (re.compile(r"(?<!\byou )(?<!\bnever )\bremind me\b(?!(?: again)? (?:of|why|what|how|who|where)\b)|"
                r"\b(?:ping|nudge|buzz) me (?:at|in|on|tomorrow|tonight|next)\b|"
                r"\bdon'?t let me forget to\b|"
                r"\b(?:set|create|add) (?:me )?(?:a |an )?reminder\b", re.I), "reminders", "create"),
    (_ask(r"(?:schedule|book|set up|add|put|create)\b.*\b(?:calendar|meeting|appointment|event|call)\b"),
     "reminders", "create"),
    (_ask(r"(?:take|make|save|add|keep) (?:a |this )?note\b|" + _OPENER[1:] +
          r"(?:note (?:that\b|(?:this |that )?down)|(?:jot|write) (?:this |that )?down)\b"), "notes", "create"),
    (re.compile(r"^\W*note\s*:", re.I), "notes", "create"),
]

_ASKS_TO_KEEP = re.compile(r"\bremind\b|\bdon'?t (?:let me )?forget\b|\b(?:ping|nudge) me\b", re.I)
_SAYS_KEPT = re.compile(r"\bgot it\b|\bi(?:'ve| have) got\b|\bwill do\b|"
                        r"\bremind(?:er)?\b|\bi(?:'ll| will) ping\b|\bnoted\b|\bsee you at\b", re.I)
NOT_KEPT = ("I haven't saved a reminder for that. Say \"remind me\" with what and when, or \"note that\" and the thing, "
            "and I will.")


def false_promise(message: str, reply: str) -> bool:
    """For a reply no tool wrote: they asked to be reminded, and it talks as if that were arranged."""
    return bool(_ASKS_TO_KEEP.search(message.replace("’", "'")) and _SAYS_KEPT.search(reply.replace("’", "'")))


def route(message: str) -> Optional[tuple[str, str]]:
    """``(tool, operation)``, or None for conversation."""
    text = (message or "").replace("’", "'")
    return next(((tool, op) for pattern, tool, op in _RULES if pattern.search(text)), None)
