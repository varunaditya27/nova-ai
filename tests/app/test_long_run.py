"""Months and years: what still comes back, what a sitting leaves behind, and how facts stay straight."""
from datetime import timedelta

from api import sittings
from background import consolidation_job
from tests.app.conftest import NOON

BRUNO = {"moment": {"summary": "Their dog Bruno got lost at the lake and came home by himself", "topics": ["bruno"], "importance": 2}}


def moment(summary, importance=3):
    return {"moment": {"summary": summary, "topics": ["t"], "importance": importance}}


def test_what_the_message_is_about_beats_what_happened_lately(say, model):
    say("bruno got lost at the lake but he came home by himself!", notes=BRUNO)
    for day in range(300, 310):
        say(f"mess lunch number {day} was bad and I felt low", days=day, session=f"s{day}",
            notes=moment(f"Mess lunch number {day} was bad and they felt low", 5), reading={"valence": -0.6, "arousal": 0.6})
    turn = say("Bruno got lost at the lake again", days=311, session="z", reading={"valence": -0.6, "arousal": 0.6})
    assert "Bruno" in turn.recalled_memories[0].memory.summary
    assert "months ago, in December" in model.last_brief


def test_asking_about_a_stretch_of_time(say, model, nova):
    say("we lost the robotics final", notes=moment("They lost the robotics final"))
    say("I got the scholarship!!", days=60, session="s2", notes=moment("They got the scholarship"))
    say("how was my december?", days=70, session="s3")                    # it is March; December is last year's
    assert "They lost the robotics final" in model.last_brief.split("asking about the past")[1]
    assert "scholarship" not in model.last_brief.split("asking about the past")[1].split("What you have")[0]
    say("what did we talk about last august?", days=71, session="s4")
    assert "nothing noted from August" in model.last_brief


def test_a_detail_nobody_noted_is_found_in_their_own_words(say, model):
    say("the physio is called Dr. Shenoy, clinic near Malleshwaram circle")
    for day in range(1, 14):
        say(f"day {day} was fine", days=day, session=f"s{day}")
    say("what was the name of my physio again?", days=40, session="y")
    assert "Dr. Shenoy" in model.last_brief
    say("what was the name of my physio?", days=80, session="z")
    assert model.last_brief.count("what was the name of my physio again") == 0, "an old question is not an answer"


def _talk(say, day, session, turns, about="graphs"):
    for n in range(turns):
        say(f"message {n} about {about}", days=day, minutes=n, session=session)


def test_the_next_conversation_picks_up_where_the_last_one_stopped(say, model, nova):
    _talk(say, 0, "s1", 4)
    model.written = "They were stuck on Dijkstra and wanted to try it again tomorrow."
    assert sittings.run(nova, now=NOON + timedelta(minutes=10)) == {"noted": 0}, "they are still talking"
    assert sittings.run(nova, now=NOON + timedelta(hours=1)) == {"noted": 1}
    assert sittings.run(nova, now=NOON + timedelta(hours=2)) == {"noted": 0}, "once is enough"
    say("hey", days=1, session="s2")
    assert "yesterday: They were stuck on Dijkstra" in model.last_brief


def test_hello_and_goodnight_are_not_worth_a_note(say, model, nova):
    say("hey")
    assert sittings.run(nova, now=NOON + timedelta(hours=1)) == {"noted": 0}


def test_a_long_sitting_does_not_lose_its_beginning(say, model):
    model.written = "It began with the rent and the landlord."
    _talk(say, 0, "s1", 24)
    assert "It began with the rent" in model.last_brief
    _, history, _ = model.asked("reply")[-1]
    assert len(history) <= 20
    log = [prompt for _, _, prompt in model.asked("log")]
    assert 1 <= len(log) <= 3 and "The entry for this conversation so far" in log[-1]


def test_a_forgotten_message_leaves_the_log_too(say, model, nova, client):
    _talk(say, 0, "s1", 4, about="the secret loan")
    model.written = "They told Nova about the secret loan."
    sittings.run(nova, now=NOON + timedelta(hours=1))
    client.delete(f"/messages/{client.get('/messages').json()[1]['message_id']}")
    say("hey", days=1, session="s2")
    assert "secret loan." not in model.last_brief
    model.written = "They talked about something else."
    assert sittings.run(nova, now=NOON + timedelta(hours=2)) == {"noted": 1}, "written again from what is left"


def test_a_month_has_its_conversations_and_its_moments(say, model, nova):
    _talk(say, 0, "s1", 4, about="the flat hunt")
    say("we scattered nani's ashes in Rishikesh", minutes=20, session="s1", notes={
        "moment": {"summary": "They scattered nani's ashes in Rishikesh", "topics": ["grief"], "importance": 5},
        "ongoing": [{"what": "Looking for a flat", "stressful": True}]})
    model.written = "They were looking for a flat."
    sittings.run(nova, now=NOON + timedelta(hours=2))
    say("how was my december?", days=70, session="s3")
    assert "They were looking for a flat." in model.last_brief and "nani's ashes" in model.last_brief


def test_a_question_about_a_month_brings_only_that_month(say, model):
    say("cisco said no after the final round", notes={"moment": {"summary": "Cisco said no after the final round", "importance": 5}})
    say("gone vegetarian for Meghana", days=60, session="s2", notes={"moment": {"summary": "Went vegetarian for Meghana"}})
    say("quick dinner ideas?", days=90, session="s3", reply="Are you still vegetarian for Meghana?")
    turn = say("how was my december?", days=90, minutes=1, session="s3")
    assert turn.recalled_memories == []
    beside = model.asked("reply")[-1][2]
    assert "Cisco said no after the final round" in beside and "vegetarian" not in beside


def test_her_last_word_is_not_in_the_log(say, model, nova):
    say("she's vegetarian so I've gone vegetarian too", reply="Have you thought of teaching her BFS?")
    sittings.run(nova, now=NOON + timedelta(hours=1))
    assert "BFS" not in model.asked("log")[-1][2]


def test_her_own_question_is_not_what_they_left_open(say, model, nova):
    say("she's vegetarian so I've gone vegetarian too", reply="What is your favourite recipe so far?")
    model.written, model.still_open = "They went vegetarian.", "Their favourite vegetarian recipe"
    sittings.run(nova, now=NOON + timedelta(hours=1))
    assert nova.sittings.noted()[0].note == "They went vegetarian."


def test_a_note_says_what_is_open_only_when_they_did(say, model, nova):
    _talk(say, 0, "s1", 4, about="the flat hunt")
    model.written, model.still_open = "They were looking for a flat.", "Whether the flat hunt ends by June"
    sittings.run(nova, now=NOON + timedelta(hours=1))
    _talk(say, 1, "s2", 4, about="graphs")
    model.still_open = "They haven't told their brother yet"
    sittings.run(nova, now=NOON + timedelta(days=1, hours=1))
    assert "The entry before this one" not in model.asked("log")[-1][2], "graphs have nothing to do with the flat"
    second, first = nova.sittings.noted()
    assert first.note == "They were looking for a flat. Still open: Whether the flat hunt ends by June."
    assert second.note == "They were looking for a flat."


def test_what_happened_last_time_did_not_happen_again(say, model, nova):
    say("my grandfather is in hospital, I'm on the bus to Hassan", session="s1")
    model.written = "Their grandfather was in hospital."
    sittings.run(nova, now=NOON + timedelta(hours=1))
    say("he passed away on friday, I was with him", days=8, session="s2")
    model.written = "Their grandfather was in hospital. He passed away on Friday."
    sittings.run(nova, now=NOON + timedelta(days=8, hours=1))
    assert "to know who is meant: Their grandfather" in model.asked("log")[-1][2]
    assert nova.sittings.noted()[0].note == "He passed away on Friday."


def test_an_old_note_is_written_again_after_forgetting(say, model, nova, client):
    _talk(say, 0, "s1", 4, about="the secret loan")
    model.written = "They told Nova about the secret loan."
    sittings.run(nova, now=NOON + timedelta(hours=1))
    said = client.get("/messages").json()[1]["message_id"]
    _talk(say, 90, "s2", 4, about="graphs")
    sittings.run(nova, now=NOON + timedelta(days=90, hours=1))
    client.delete(f"/messages/{said}")
    assert nova.sittings.noted() == [], "the one after was written with it in view"
    model.written = "They talked."
    assert sittings.run(nova, now=NOON + timedelta(days=90, hours=2)) == {"noted": 2}
    assert sittings.run(nova, now=NOON + timedelta(days=90, hours=3)) == {"noted": 0}


def test_an_old_fact_can_still_change(say, model, nova):
    say("I play the violin", notes={"facts": ["Plays the violin"]})
    say("facts", days=1, notes={"facts": [f"Thing{n} owner{n} item{n}" for n in range(40)]})
    say("I sold my violin, I don't play the violin any more", days=300, session="s2")
    _, _, prompt = model.asked("notes")[-1]
    assert "Plays the violin" in prompt


def test_somebody_they_are_talking_about_comes_with_more_than_the_latest_note(say, model):
    for day, note in enumerate(["Lives in Pune", "Is allergic to cats", "Got a new job"]):
        say(f"Meera news {day}", days=day, notes={"people": [{"name": "Meera", "relationship": "family", "note": note}]})
    say("what should I get Meera for her birthday?", days=5, session="s2")
    assert "Lives in Pune; Is allergic to cats; Got a new job" in model.last_brief
    say("hey", days=6, session="s3")
    assert "Is allergic to cats" not in model.last_brief


def test_facts_that_contradict_or_repeat_are_settled(say, nova, model):
    say("a", notes={"facts": ["Eats only vegetarian food at home"]})
    say("b", days=20, session="s2", notes={"facts": ["Eats chicken and vegetarian food at home"]})
    for day in (21, 22, 23):
        say("c", days=day, notes=moment(f"Something entirely different {day * 7}"))
    model.verdict = "replaced"
    assert consolidation_job.run(nova, NOON + timedelta(days=40))["tidied"] == 1
    assert [f.statement for f in nova.memories.active_semantic(nova.default_user_id)] == ["Eats chicken and vegetarian food at home"]


def test_other_peoples_examples_are_out_of_reach_when_they_ask_her_to_remember(say, model):
    say("rough day", reply="Rough how?")
    model.notes = None
    seen = []
    model.reply = lambda prompt: seen.append(model.shown_examples) or "ok"
    say("rough day again", minutes=1)
    say("what did I tell you about my aunt?", minutes=2)
    assert seen == [True, False]


def test_asked_about_something_never_told_she_is_told_she_has_nothing(say, model):
    say("my sister Meera got the job", notes={"people": [{"name": "Meera", "relationship": "family", "note": "Got the job"}]})
    say("do you remember my cat's name?", days=9, session="s2")
    assert "Nothing you hold uses these words: cat" in model.last_brief
    say("do you remember what Meera got?", days=10, session="s3")
    assert "Nothing you hold uses these words" not in model.last_brief


def test_a_sitting_note_can_be_read_and_put_right(say, model, nova, client):
    _talk(say, 0, "s1", 4)
    model.written = "They were stuck on Dijkstra."
    sittings.run(nova, now=NOON + timedelta(hours=1))
    sitting = client.get("/sessions").json()[0]
    assert sitting["note"] == "They were stuck on Dijkstra." and sitting["first_message_id"]
    assert client.put(f"/sessions/{sitting['session_key']}/note", json={"note": "It was Bellman-Ford."}).status_code == 200
    say("hey", days=1, session="s2")
    assert "yesterday: It was Bellman-Ford." in model.last_brief


def test_what_is_new_is_kept_even_when_it_was_filed_nowhere(say, nova):
    say("microsoft rejected me after the final round", notes={"news": "Was rejected by Microsoft after the final round"})
    say("I play the violin", minutes=1, notes={"news": "Plays the violin", "facts": ["Plays the violin"]})
    say("explain BFS in two lines", minutes=2, notes={"news": "Asked for an explanation of BFS"})
    assert [m.summary for m in nova.memories.candidate_memories(nova.default_user_id)] == ["Was rejected by Microsoft after the final round"]


def test_two_heavy_messages_are_a_conversation(say, nova, model):
    model.written = "Their grandfather died on Friday."
    say("he passed away on friday")
    say("I keep thinking about how he used to whistle", minutes=2)
    assert sittings.run(nova, now=NOON + timedelta(hours=1)) == {"noted": 1}


def test_a_month_with_no_notes_still_has_what_they_said(say, model):
    say("microsoft said no after the final round")
    say("how was my december?", days=30, session="s2")
    assert 'they said "microsoft said no after the final round"' in model.last_brief


def test_a_question_about_themselves_is_looked_up(say, model):
    say("moved to a flat in Vijayanagar, great area")
    for day in range(1, 12):
        say(f"day {day} was fine", days=day, session=f"s{day}")
    say("which area do I live in now?", days=20, session="z")
    assert "Vijayanagar" in model.last_brief


def test_hello_has_no_mood(say, model):
    say("hey", reading={"primary_label": "contentment", "valence": 0.8})
    assert "They sound" not in model.last_brief and "Answer in kind" in model.last_brief
