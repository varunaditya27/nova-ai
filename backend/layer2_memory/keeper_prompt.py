"""What the Keeper is asked (architecture doc §12): the instruction, worked examples and prompt."""

from __future__ import annotations

import json

RELATIONSHIPS = ("family", "partner", "ex", "close friend", "friend", "classmate", "colleague",
                 "manager", "teacher", "mentor", "acquaintance", "pet")
LIFE_EVENT_KINDS = ("career_transition", "educational_transition", "relational_major",
                    "geographic_relocation", "major_loss", "health_major")

_INSTRUCTION = """You keep the memory notes for Nova, a companion app with one user. Read what the user just said and note only what the USER stated, in short third-person English notes that keep names, places, dates, numbers and details such as which year of college. Resolve "it" and "she" from the conversation.

Return JSON containing ONLY the keys that apply. Most messages need no key at all: return {}.
"facts": new lasting truths about the user: name, work, studies, home, tastes, habits, health, beliefs, plans, how they want to be spoken to.
"changed": known facts that this message makes wrong: [{"id": "F2", "now": the new truth, or null if simply over}].
"name": the user's own name, only if they tell it.
"people": people or pets in the user's life: [{"name", "relationship": one of RELATIONSHIPS, "note": what we learned about them}].
"helps" and "upsets": what the user says helps them, or asks Nova not to do or bring up: [short notes].
"ongoing": things that will go on for weeks: [{"what", "stressful": true or false}]. Not single events.
"ended": ongoing things that are over: [{"id": "S1", "quote": their words that show it is over}].
"follow_up": one dated thing ahead worth asking about afterwards: {"about", "date": "YYYY-MM-DD" from the CALENDAR}.
"answered": open threads whose outcome they just told: [{"id": "T1", "quote": their words about that outcome}].
"moment": something they will remember in a year: {"summary", "topics": [short words], "importance": 1 to 5}.
"life_event": a turning point that has happened: {"title", "kind": one of KINDS}.

Leave out guesses, passing moods, meals, small talk, general questions, jokes, "if" and "maybe", and anything already known."""

# Worked examples, sent as earlier turns: a 7B model follows these far better than more rules.
_EXAMPLE_KNOWN = {"F1": "Works at a bakery", "F2": "Lives with cousin Tara", "S1": "Looking for a new flat",
                  "T1": "Driving test on March 3"}
_EXAMPLE_CALENDAR = "Today is Wed 2025-03-05. Thu 2025-03-06, Fri 2025-03-07, Sat 2025-03-08, Sun 2025-03-09."
_EXAMPLES = [
    ("had noodles for lunch. if i win the lottery im buying that restaurant lol", {}),
    ("dentist on friday, ugh, i hate drills",
     {"follow_up": {"about": "The dentist appointment", "date": "2025-03-07"}}),
    ("passed my driving test, finally!!",
     {"answered": [{"id": "T1", "quote": "passed my driving test"}],
      "moment": {"summary": "Passed the driving test", "topics": ["driving test"], "importance": 4}}),
    ("im allergic to shellfish btw. and my friend Omar is getting married on saturday, im giving a speech",
     {"facts": ["Is allergic to shellfish"],
      "people": [{"name": "Omar", "relationship": "friend", "note": "Is getting married on 2025-03-08"}],
      "follow_up": {"about": "The speech at Omar's wedding", "date": "2025-03-08"}}),
    ("today was my last day at the bakery. six years. i cried in the car",
     {"changed": [{"id": "F1", "now": None}],
      "moment": {"summary": "Last day at the bakery after six years, cried in the car", "topics": ["bakery", "leaving"],
                 "importance": 5},
      "life_event": {"title": "Left the bakery after six years", "kind": "career_transition"}}),
    ("we lost my uncle Ravi last night",
     {"people": [{"name": "Ravi", "relationship": "family", "note": "Uncle, died on 2025-03-04"}],
      "moment": {"summary": "Uncle Ravi died", "topics": ["uncle ravi", "loss"], "importance": 5},
      "life_event": {"title": "Lost uncle Ravi", "kind": "major_loss"}}),
    ("moved to Leeds last month for the new job at Nestle, tara cried at the station. also ive given up coffee",
     {"changed": [{"id": "F1", "now": "Works at Nestle"}, {"id": "F2", "now": "Lives in Leeds"}],
      "facts": ["Has given up coffee"],
      "life_event": {"title": "Moved to Leeds for a job at Nestle", "kind": "geographic_relocation"}}),
    ("when im stressed pls dont give me advice, just listen. and dont ask about my dad ok",
     {"helps": ["Being listened to without advice when stressed"], "upsets": ["Being asked about their dad"]}),
    ("dadi hospital mein hai since monday, going there every evening",
     {"people": [{"name": "Dadi", "relationship": "family", "note": "In hospital since 2025-03-03"}],
      "ongoing": [{"what": "Grandmother (Dadi) is in hospital, visiting every evening", "stressful": True}]}),
]


def build_prompt(message: str, *, known: dict[str, str], calendar: str, before: str = "") -> str:
    known_lines = "\n".join(f"{key}: {text}" for key, text in known.items()) or "(nothing yet)"
    earlier = f"EARLIER IN THE CONVERSATION\n{before}\n\n" if before else ""
    return (f"CALENDAR\n{calendar}\n\nALREADY KNOWN (F = fact, S = ongoing, T = open thread)\n"
            f"{known_lines}\n\n{earlier}THE USER JUST SAID\n{message.strip()[:4000]}\n\nJSON:")


def example_turns() -> list[dict]:
    turns = []
    for said, notes in _EXAMPLES:
        turns.append({"role": "user", "content": build_prompt(said, known=_EXAMPLE_KNOWN,
                                                              calendar=_EXAMPLE_CALENDAR)})
        turns.append({"role": "assistant", "content": json.dumps(notes)})
    return turns


def system_prompt() -> str:
    return (_INSTRUCTION.replace("RELATIONSHIPS", ", ".join(RELATIONSHIPS))
            .replace("KINDS", ", ".join(LIFE_EVENT_KINDS)))
