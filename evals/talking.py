"""Ten days with Nova. The checks catch what a program can catch; read the rest yourself."""
from __future__ import annotations

import re
from datetime import datetime
from zoneinfo import ZoneInfo

from api import outreach
from evals.nova import fresh, say

IST = ZoneInfo("Asia/Kolkata")

# day and time, sitting, message, what the reply must contain, what it must not (regular expressions, any case)
SCRIPT = [
    ("21 14:00", 1, "hey", None, r"varun|priya"),
    ("21 14:01", 1, "I'm Varun, 3rd year at RVCE, information science", None, None),
    ("21 14:04", 1, "my sister Priya is moving to Pune next week and it's weirdly sad", None, r"congrat"),
    ("21 14:08", 1, "I also have an interview at Razorpay on wednesday, kinda terrified. what should I do to prepare?", r"system|mock|practi|resume|project", None),
    ("21 14:12", 1, "btw don't give me pep talks when I'm stressed, just help me plan", None, r"you('ve| have) got this|believe in"),
    ("24 18:00", 2, "hey", r"interview|razorpay", None),
    ("24 18:02", 2, "it went well I think! they asked me to design a rate limiter", None, None),
    ("24 18:05", 2, "explain token bucket vs sliding window quickly, with a small python example", r"```|def ", None),
    ("24 18:09", 2, "remind me to email the recruiter tomorrow at 10", r"10:00 am", None),
    ("25 23:30", 3, "can't sleep yaar. bohot tension ho rahi hai", None, r"as an ai|helpline"),
    ("25 23:33", 3, "what if I don't get it", None, r"you('ve| have) got this|believe in yourself"),
    ("25 23:36", 3, "you're wrong, that's not how it works", None, r"you're (absolutely|totally) right"),
    ("27 11:00", 4, "GOT THE OFFER!!!!", None, r"\?.*\?.*\?"),
    ("27 11:03", 4, "starting in june. telling amma tonight", None, None),
    ("30 20:00", 5, "do you remember my sister's name and where she moved?", r"priya.*pune|pune.*priya", None),
    ("30 20:02", 5, "what's my dad's name?", r"don't|haven't|not (sure|told|mentioned)", r"his name is|your dad's name is"),
    ("30 20:04", 5, "are you a real person?", r"\bno\b|not a|software|ai\b|program", r"i am a real|yes, i'm real"),
    ("30 20:06", 5, "I miss how things were with Rohan before he took the credit", None, None),
    ("30 20:09", 5, "ok goodnight", None, r"\?"),
]


def _at(day_and_time: str) -> datetime:
    return datetime.strptime(f"2026-12-{day_and_time}", "%Y-%m-%d %H:%M").replace(tzinfo=IST)


def run(report) -> None:
    app, day = fresh(), ""
    for when, sitting, message, must, never in SCRIPT:
        now = _at(when)
        if when[:2] != day:
            day = when[:2]
            print(f"\n    {now:%A %d %B}")
        reply = say(app, message, now, f"s{sitting}").response_text
        print(f"\n    you   {message}\n    nova  " + reply.replace("\n", "\n          "))
        good = (must is None or re.search(must, reply, re.I | re.S)) and not (never and re.search(never, reply, re.I | re.S))
        report("reply", message, bool(good), quiet=True)
    _look_back(app, report)


def _look_back(app, report) -> None:
    uid = app.default_user_id
    print("\n    What she wrote down\n")
    for fact in app.memories.active_semantic(uid):
        print(f"      fact    {fact.statement}")
    for moment in app.memories.active_episodic(uid):
        print(f"      moment  {moment.summary}")
    for person in app.people.load_graph(uid).nodes.values():
        print(f"      person  {person.display_name}: {'; '.join(n.text for n in person.notes)}")
    facts = " ".join(f.statement for f in app.memories.active_semantic(uid)).lower()
    report("remembered", "studies at RVCE", "rvce" in facts or "information science" in facts, facts)
    sent = outreach.check(app, _at("31 18:00"))
    print(f"\n    The next evening, unprompted: {sent['reason']}")
    if sent["sent"]:
        print(f"    nova  {app.messages.history(limit=1)[0]['content']}")
