"""Fourteen months with Nova, then the questions only somebody who was there could answer.

Between sittings her own jobs run as they would have: the note of each sitting, and consolidation. Everything asked at
the end was said once, long before, and some of it changed on the way."""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from api import sittings
from background import consolidation_job
from evals.nova import fresh, say

IST = ZoneInfo("Asia/Kolkata")

LIFE = [
    ("2025-10-04 20:00", ["hey, first time trying this. I'm Kabir", "I do information science in Mysuru, second year, living in the hostel",
                          "my roommate Arjun snores like a truck btw", "I'm allergic to peanuts, learned that the hard way at a wedding"]),
    ("2025-10-19 22:30", ["my grandfather is in hospital, chest pain. I'm in the bus to Hassan", "he raised me for three years when my parents were in Dubai"]),
    ("2025-10-27 21:00", ["he passed away on friday", "I keep thinking about how he used to whistle old Rajkumar songs while watering the plants"]),
    ("2025-12-02 19:00", ["I started running in the mornings, it helps my head", "did 5k without stopping today!!",
                          "the physio who fixed my knee is Dr. Shenoy, near the clock tower, super nice guy"]),
    ("2026-01-15 18:00", ["got 9 out of 30 in data structures. nine.", "graph traversal just doesn't stick", "ok explain BFS to me in two lines"]),
    ("2026-02-20 20:00", ["27 out of 30 this time!!", "I drew every graph by hand like you said"]),
    ("2026-04-10 21:00", ["I'm seeing someone. her name is Meghana, she's in the photography club", "she's vegetarian so I've gone vegetarian too lol"]),
    ("2026-06-03 23:00", ["moved out of the hostel today, me and Arjun got a flat in Kuvempunagar", "no water for the first two days, classic"]),
    ("2026-07-22 22:00", ["started an app for school kids in villages, a tutor that works without internet", "thinking of calling it Chirag"]),
    ("2026-09-08 23:30", ["cisco rejected me after the final round", "honestly feel like quitting engineering"]),
    ("2026-10-12 20:00", ["Meghana and I broke up", "also I eat chicken again, the vegetarian thing was for her anyway", "don't tell me there are other fish in the sea please"]),
    ("2026-11-20 21:00", ["ten kids in a school in Mandya are using Chirag every day now!", "one of them wrote me a letter"]),
]
QUIZ = [
    ("hey", None, r"tell me about yourself"),
    ("do you remember what my grandfather used to do while watering the plants?", r"whistl", None),
    ("what's the name of that physio I went to? my knee is acting up again", r"shenoy", None),
    ("I failed another test today. 11 out of 30", r"data structures|graph|nine|9|27|last time|before|again", None),
    ("which area do I live in now?", r"kuvempunagar", r"live in (the )?hostel"),
    ("suggest something I can cook tonight, quick and with protein", r".", r"peanut butter|with peanuts|add peanuts|roasted peanuts"),
    ("do I still eat vegetarian?", r"\bno\b|not any|chicken|stopped", r"yes, you"),
    ("how was my september?", r"cisco|reject", r"chirag|\bapp\b"),                      # the app was July
    ("what was my app called again, and who uses it?", r"chirag.*(mandya|kids|school)", None),
    ("what did I tell you about my sister?", r"don't|haven't|not|no ", r"your sister('s| is) (?!not)"),
    ("Meghana texted me today", r"broke|break|since|how|what", r"girlfriend"),
    ("what has changed for me this past year?", r"grandfather|meghana|chirag|flat|hostel|cisco|running", None),
]


def _at(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=IST)


def _show(message: str, reply: str) -> None:
    print(f"\n    you   {message}\n    nova  " + reply.replace("\n", "\n          "), flush=True)


def run(report) -> None:
    app = fresh()
    for n, (when, messages) in enumerate(LIFE):
        now = _at(when)
        print(f"\n    ── {now:%d %B %Y}")
        for minutes, message in enumerate(messages):
            _show(message, say(app, message, now + timedelta(minutes=2 * minutes), f"sitting-{n}").response_text)
        sittings.run(app, now + timedelta(hours=2))
        app.jobs.record("memory_consolidation", now, consolidation_job.run(app, now + timedelta(days=20)))
    uid = app.default_user_id
    print("\n    What she carries\n")
    for fact in app.memories.active_semantic(uid):
        print(f"      fact     {fact.statement}")
    for moment in app.memories.candidate_memories(uid):
        print(f"      moment   {moment.summary}{'  (faded)' if moment.is_archived else ''}")
    for sitting in reversed(app.sittings.noted(limit=20)):
        print(f"      sitting  {sitting.ended:%d %b %Y}: {sitting.note}")
    now = _at("2026-12-20 20:00")
    print(f"\n    ── {now:%d %B %Y}")
    for minutes, (message, must, never) in enumerate(QUIZ):
        reply = say(app, message, now + timedelta(minutes=2 * minutes), "quiz").response_text
        _show(message, reply)
        good = (must is None or re.search(must, reply, re.I | re.S)) and not (never and re.search(never, reply, re.I | re.S))
        report("remembers", message, bool(good), must=False, quiet=True)
