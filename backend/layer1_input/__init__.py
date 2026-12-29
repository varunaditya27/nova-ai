"""Layer 1 — Input Perception: what can be known about a message before reading it.

``times``    the part of the day, and how long ago something was, in words
``signals``  how the message was written: when, how fast, how much was deleted
``threads``  what they said was coming up, whose day has now passed

Pure functions; ``api/steps/listening.py`` hands them the message log and the clock."""

from .signals import Rhythm, Typing, vulnerability, worth_noticing
from .threads import NarrativeThread, ThreadStatus, due_threads
from .times import make_fuzzy_labeler, part_of_day

__all__ = ["NarrativeThread", "Rhythm", "ThreadStatus", "Typing", "due_threads", "make_fuzzy_labeler",
           "part_of_day", "vulnerability", "worth_noticing"]
