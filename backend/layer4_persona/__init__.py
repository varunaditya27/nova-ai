"""Layer 4 — Persona and Generation: who is answering, and the answer.

``relationship`` how well they know each other, ``style_learning`` how this person likes to talk, ``length`` how long
the reply should be, ``drift_detector`` what to do when they ask Nova to stop being herself, ``reply_brief`` everything
one reply needs in plain language, ``reply_writer`` one model call and a deterministic polish."""

from backend.layer4_persona.drift_detector import identity_directives
from backend.layer4_persona.length import reply_length
from backend.layer4_persona.relationship import RelationshipState
from backend.layer4_persona.reply_brief import ASK_NOTHING, ReplyBrief, build_system_prompt, with_other_people
from backend.layer4_persona.reply_writer import polish, write_reply
from backend.layer4_persona.style_learning import how_they_talk

__all__ = ["ASK_NOTHING", "RelationshipState", "ReplyBrief", "build_system_prompt", "how_they_talk", "identity_directives",
           "polish", "reply_length", "with_other_people", "write_reply"]
