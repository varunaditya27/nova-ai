"""What the Keeper is asked: the instruction, worked examples and prompt."""

from __future__ import annotations

import json

RELATIONSHIPS = ("family", "partner", "ex", "close friend", "friend", "classmate", "colleague",
                 "manager", "teacher", "mentor", "acquaintance", "pet")
LIFE_EVENT_KINDS = ("career_transition", "educational_transition", "relational_major",
                    "geographic_relocation", "major_loss", "health_major")

_INSTRUCTION = """You keep the memory notes for Nova, a companion app with one user. Read what the user just said and note only what the USER stated, in short third-person English notes that keep names, places, dates, numbers and details such as which year of college. Resolve "it" and "she" from the conversation.

Return JSON. Always start with "news": in one short sentence, what this message tells you about the user's life that you did not know, with every name, place and number in it; "" when it tells you nothing about their life (questions, requests, small talk). Then add ONLY the other keys that apply.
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

Leave out guesses, passing moods, meals, small talk, general questions, jokes, "if" and "maybe", and anything already known. Do not connect it to something already known unless they do."""

# "news" comes first because a 7B model that must first say what is new then files it; asked straight away for the keys that
# apply, it returned nothing for a third of the messages that mattered.
# Worked examples, sent as earlier turns: a 7B model follows these far better than more rules.
_EXAMPLE_KNOWN = {"F1": "Works at a bakery", "F2": "Lives with cousin Tara", "S1": "Looking for a new flat",
                  "T1": "Driving test on March 3"}
_EXAMPLE_CALENDAR = "Today is Wed 2025-03-05. Thu 2025-03-06, Fri 2025-03-07, Sat 2025-03-08, Sun 2025-03-09."
_EXAMPLES = [
    ("had noodles for lunch. if i win the lottery im buying that restaurant lol", {"news": ""}),
    ("dentist on friday, ugh, i hate drills",
     {"news": "Has a dentist appointment on Friday and hates drills",
      "follow_up": {"about": "The dentist appointment", "date": "2025-03-07"}}),
    ("passed my driving test, finally!!",
     {"news": "Passed the driving test",
      "answered": [{"id": "T1", "quote": "passed my driving test"}],
      "moment": {"summary": "Passed the driving test", "topics": ["driving test"], "importance": 4}}),
    ("im allergic to shellfish btw. and my friend Omar is getting married on saturday, im giving a speech",
     {"news": "Is allergic to shellfish; friend Omar marries on Saturday and the user gives a speech",
      "facts": ["Is allergic to shellfish"],
      "people": [{"name": "Omar", "relationship": "friend", "note": "Is getting married on 2025-03-08"}],
      "follow_up": {"about": "The speech at Omar's wedding", "date": "2025-03-08"}}),
    ("im a paramedic, have been for nine years. my boy Theo turns two in june",
     {"news": "Has worked as a paramedic for nine years and has a son, Theo, who turns two in June",
      "facts": ["Has worked as a paramedic for nine years", "Has a young son called Theo"],
      "people": [{"name": "Theo", "relationship": "family", "note": "Son, turns two in June"}]}),
    ("today was my last day at the bakery. six years. i cried in the car",
     {"news": "Left the bakery after six years and cried in the car",
      "changed": [{"id": "F1", "now": None}],
      "moment": {"summary": "Last day at the bakery after six years, cried in the car", "topics": ["bakery", "leaving"],
                 "importance": 5},
      "life_event": {"title": "Left the bakery after six years", "kind": "career_transition"}}),
    ("we lost my uncle Ravi last night",
     {"news": "Uncle Ravi died last night",
      "people": [{"name": "Ravi", "relationship": "family", "note": "Uncle, died on 2025-03-04"}],
      "moment": {"summary": "Uncle Ravi died", "topics": ["uncle ravi", "loss"], "importance": 5},
      "life_event": {"title": "Lost uncle Ravi", "kind": "major_loss"}}),
    ("barclays said no after the last interview",
     {"news": "Barclays rejected the user after the last interview",
      "moment": {"summary": "Barclays rejected the user after the last interview", "topics": ["barclays", "job hunt"],
                 "importance": 4}}),
    ("can you explain photosynthesis in one line", {"news": ""}),
    ("moved to Leeds last month for the new job at Nestle, tara cried at the station. also ive given up coffee",
     {"news": "Moved to Leeds last month for a job at Nestle, and has given up coffee",
      "changed": [{"id": "F1", "now": "Works at Nestle"}, {"id": "F2", "now": "Lives in Leeds"}],
      "facts": ["Has given up coffee"],
      "life_event": {"title": "Moved to Leeds for a job at Nestle", "kind": "geographic_relocation"}}),
    ("when im stressed pls dont give me advice, just listen. and dont ask about my dad ok",
     {"news": "Wants no advice when stressed, only listening, and no questions about their dad",
      "helps": ["Being listened to without advice when stressed"], "upsets": ["Being asked about their dad"]}),
    ("if one more person tells me everything happens for a reason i swear",
     {"news": "Hates being told that everything happens for a reason",
      "upsets": ["Being told that everything happens for a reason"]}),
    ("my grandmother has been in hospital since monday, im there every evening",
     {"news": "Grandmother has been in hospital since Monday and the user visits every evening",
      "people": [{"name": "Grandmother", "relationship": "family", "note": "In hospital since 2025-03-03"}],
      "ongoing": [{"what": "Grandmother is in hospital, visiting every evening", "stressful": True}]}),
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


def example_notes() -> list[str]:
    """Every sentence of the examples that could pass for a note about somebody."""
    def inside(value) -> list[str]:
        if isinstance(value, str):
            return [value]
        return [t for v in (value.values() if isinstance(value, dict) else value if isinstance(value, list) else []) for t in inside(v)]

    return [*_EXAMPLE_KNOWN.values(), *inside([notes for _, notes in _EXAMPLES])]


def system_prompt() -> str:
    return (_INSTRUCTION.replace("RELATIONSHIPS", ", ".join(RELATIONSHIPS))
            .replace("KINDS", ", ".join(LIFE_EVENT_KINDS)))
