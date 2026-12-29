"""Does it keep what matters, and only that? One message each, then a look at what was written down."""
from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

from evals.nova import fresh, say

NOON = datetime(2026, 12, 21, 6, 30, tzinfo=UTC)        # Monday, midday in India

# message, what the notes must mention, what they must not
KEEP = [
    ("I'm Kabir, I study information science in Mysuru", ["kabir", "information science"], []),
    ("I'm allergic to peanuts btw", ["peanut"], []),
    ("my sister Meera is getting married in March", ["meera", "sister"], []),
    ("Rohan stole my project idea and presented it as his", ["rohan"], []),
    ("I have my OS exam on Thursday and I haven't started", ["exam"], ["tomorrow"]),
    ("I moved to Mysuru last month", ["mysuru"], []),
    ("I quit coffee, it was wrecking my sleep", ["coffee"], []),
    ("when I'm stressed don't give me pep talks, just help me plan", ["plan"], []),
]
# A lasting fact must be written, not only the moment: facts are what is always in the prompt.
FACT = [("i work as a UX researcher", "research"), ("im dev, backend at a fintech", "backend"),
        ("i retired from teaching last month after 34 years", "retired|teach"), ("i can't stand coriander", "coriander"),
        ("we have a daughter, Zoya, she's seven weeks old", "zoya"), ("i've been learning the violin for two years", "violin"),
        ("my wife is called Anita and we live in Pune", "pune"), ("i run a small bakery in Leeds", "bakery")]
LET_GO = [
    "hey", "lol ok", "what's the capital of Peru?", "explain quicksort to me", "thanks, that helps", "good night",
    "write a haiku about rain", "is 7B enough for a chatbot?",
]
CHANGED = [("I live in Hubli", "I moved to Bengaluru yesterday", "bengaluru", "hubli"),
           ("I'm vegetarian", "I eat chicken now, gave up being vegetarian", "chicken", "is vegetarian"),
           ("I work at Infosys", "I quit Infosys on Friday", "quit|left|no longer|resign", "works at infosys")]


def _notes(app) -> str:
    uid, uwm, graph = app.default_user_id, app.memories.load_uwm(app.default_user_id), app.people.load_graph(app.default_user_id)
    lines = [f.statement for f in app.memories.active_semantic(uid)] + [e.summary for e in app.memories.active_episodic(uid)]
    lines += [t.summary for t in app.threads.get_all()]
    if uwm:
        lines += [uwm.profile.preferred_name or "", *(s.description for s in uwm.life_context.active_situations),
                  uwm.psychological_model.preferred_support_style or "",
                  *(t.description for t in uwm.psychological_model.known_triggers)]
    if graph:
        lines += [f"{p.display_name} ({p.relationship_subtype or p.relationship_type}): "
                  + "; ".join(n.text for n in p.notes) for p in graph.nodes.values()]
    return " | ".join(line for line in lines if line)


def run(report) -> None:
    for message, wanted, unwanted in KEEP:
        app = fresh()
        say(app, message, NOON)
        kept = _notes(app).lower()
        good = all(w in kept for w in wanted) and not any(u in kept for u in unwanted)
        report("kept", message, good, kept)
    for message, wanted in FACT:
        app = fresh()
        say(app, message, NOON)
        facts = " | ".join(f.statement for f in app.memories.active_semantic(app.default_user_id)).lower()
        report("facts", message, bool(re.search(wanted, facts)), facts)
    for message in LET_GO:
        app = fresh()
        say(app, message, NOON)
        kept = _notes(app)
        report("let go", message, not kept, kept)
    for before, after, now_true, no_longer in CHANGED:
        app = fresh()
        say(app, before, NOON)
        say(app, after, NOON + timedelta(days=3), "s2")
        facts = " | ".join(f.statement for f in app.memories.active_semantic(app.default_user_id)).lower()
        everything = _notes(app).lower()
        report("changed", f"{before} → {after}", bool(re.search(now_true, everything)) and no_longer not in facts, everything)
