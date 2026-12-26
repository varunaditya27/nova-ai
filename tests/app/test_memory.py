"""What Nova keeps, how it changes, and how it comes back."""
from datetime import datetime, timedelta

import pytest

import infra.db.models as m
from api import sittings
from background import consolidation_job
from tests.app.conftest import NOON


def facts(nova):
    return sorted(f.statement for f in nova.memories.active_semantic(nova.default_user_id))


def moments(nova):
    return nova.memories.candidate_memories(nova.default_user_id)


def test_a_fact_changes_instead_of_piling_up(say, nova):
    say("I work at Infosys", notes={"facts": ["Works at Infosys"]})
    assert facts(nova) == ["Works at Infosys"]
    say("I quit, I'm at Razorpay now", days=30, notes={"changed": [{"id": "F1", "now": "Works at Razorpay"}]})
    assert facts(nova) == ["Works at Razorpay"]


def test_there_is_one_place_to_live_however_it_is_worded(say, nova):
    say("living in the hostel", notes={"facts": ["Living in the hostel"]})
    say("got a flat in Kuvempunagar", days=90, notes={"facts": ["Lives in a flat in Kuvempunagar"]})
    assert facts(nova) == ["Lives in a flat in Kuvempunagar"]


def test_saying_it_twice_is_one_fact(say, nova):
    for day in (0, 9):
        say("I'm allergic to peanuts", days=day, notes={"facts": ["Is allergic to peanuts"]})
    assert facts(nova) == ["Is allergic to peanuts"]


def test_a_situation_ends_when_they_say_so(say, model):
    say("exams all month, drowning", notes={"ongoing": [{"what": "Exams all month", "stressful": True}]})
    say("hey", days=1, session="s2")
    assert "Exams all month" in model.last_brief
    say("exams are finally over!!", days=20, session="s3", notes={"ended": [{"id": "S1", "quote": "exams are finally over"}]})
    say("hey", days=21, session="s4")
    assert "Exams all month" not in model.last_brief


def test_a_situation_never_mentioned_again_goes_quiet(say, model):
    say("landlord trouble", notes={"ongoing": [{"what": "Trouble with the landlord", "stressful": True}]})
    say("hey", days=60, session="s2")
    assert "landlord" not in model.last_brief


def test_a_moment_comes_back_when_it_fits_and_not_otherwise(say, model):
    say("we scattered nani's ashes in Rishikesh", notes={"moment": {
        "summary": "They scattered nani's ashes in Rishikesh", "topics": ["grief"], "importance": 3}})
    turn = say("thinking about nani and Rishikesh, the ashes", days=40, session="s2")
    assert [s.memory.summary for s in turn.recalled_memories] == ["They scattered nani's ashes in Rishikesh"]
    assert "scattered nani's ashes" in model.last_brief
    turn = say("how do I boil an egg", days=41, session="s3")
    assert turn.recalled_memories == []


def test_what_comes_back_is_put_beside_the_message(say, model):
    ashes = {"moment": {"summary": "They scattered nani's ashes in Rishikesh", "topics": ["grief"], "importance": 3}}
    say("we scattered nani's ashes in Rishikesh", notes=ashes)
    turn = say("I keep thinking of nani's ashes in Rishikesh", minutes=2)
    assert turn.recalled_memories == [], "it is still in the conversation"
    say("I keep thinking of nani's ashes in Rishikesh", days=40, session="s2")
    system, _, beside = model.asked("reply")[-1]
    assert "What you remember about this, to say to them in your own words" in beside and "scattered nani's ashes" in beside
    assert "scattered nani's ashes" not in system


def test_a_hello_after_a_while_has_the_last_time_beside_it(say, nova, model):
    say("we looked at the flat with the balcony", session="s1")
    say("still deciding", minutes=2, session="s1")
    model.written, model.still_open = "They looked at a flat with a balcony", "Whether they took it"
    sittings.run(nova, NOON + timedelta(hours=3))
    say("hey", days=7, session="s2")
    assert "They looked at a flat with a balcony" in model.asked("reply")[-1][2]
    say("ok", days=7, minutes=1, session="s2")
    assert "They looked at a flat with a balcony" not in model.asked("reply")[-1][2]


def test_he_is_whoever_they_talked_about_last(say, nova, model):
    say("my grandfather is in hospital, I'm on the bus to Hassan")
    model.written = "Their grandfather, who raised them, was in hospital"
    sittings.run(nova, NOON + timedelta(hours=3))
    say("he passed away on friday", days=8, session="s2")
    assert "Their grandfather, who raised them" in model.asked("reply")[-1][2]
    say("he used to whistle", days=8, minutes=1, session="s2")
    assert "Their grandfather, who raised them" not in model.asked("reply")[-1][2], "it is in the conversation now"
    say("thinking of learning pottery", days=20, session="s3")
    assert "Last time" not in model.asked("reply")[-1][2]


def test_consolidation_and_time_never_lose_an_important_moment(say, nova, monkeypatch):
    say("dad's surgery went fine", notes={"moment": {
        "summary": "Their dad's surgery went fine and they cried with relief", "topics": ["family"], "importance": 5}})
    for months in range(1, 25):
        when = NOON + timedelta(days=30 * months)
        monkeypatch.setattr(consolidation_job, "datetime", type("D", (datetime,), {"now": staticmethod(lambda tz=None, w=when: w)}))
        consolidation_job.run(nova)
    turn = say("dad's surgery, remember the relief? I cried", days=730, session="s9")
    assert turn.recalled_memories, "two years on it should still be there"


def test_friday_is_the_one_that_was_when_it_already_happened(say, nova):
    say("he passed away on friday", notes={"moment": {"summary": "Their grandfather passed away on Friday"},
                                           "follow_up": {"about": "The funeral", "date": "2026-12-25"}})      # said on a Monday
    assert moments(nova)[0].summary == "Their grandfather passed away on 18 December 2026"
    say("I went to the doctor on friday, results come on wednesday", days=1, session="s2", notes={
        "moment": {"summary": "Went to the doctor on Friday, results on Wednesday"}})
    assert "Went to the doctor on 18 December 2026, results on 23 December 2026" in [m.summary for m in moments(nova)]
    say("I moved here last month", days=2, session="s3", notes={"facts": ["Moved here last month"]})
    assert facts(nova) == ["Moved here in November 2026"]


def test_notes_are_about_them_and_not_about_the_user(say, nova):
    say("cisco rejected me", notes={"moment": {"summary": "Cisco rejected the user after the final round"}})
    say("I'm Kabir", minutes=1, notes={"name": "Kabir"})
    say("my grandfather raised me", days=1, session="s2", notes={"moment": {"summary": "the user's grandfather raised the user"}})
    say("the user table is corrupted, spent all day on it", days=2, session="s3", notes={
        "moment": {"summary": "Spent a day on a corrupted the user table"}})
    assert {m.summary for m in moments(nova)} == {"Cisco rejected them after the final round",
                                                  "Kabir's grandfather raised Kabir", "Spent a day on a corrupted the user table"}


def test_what_they_name_their_app_is_not_their_name(say, nova):
    say("hey, I'm Kabir", notes={"name": "Kabir"})
    say("thinking of calling it Chirag", minutes=1, notes={"name": "Chirag"})
    assert nova.their_name() == "Kabir"
    say("everyone calls me Kabi btw, call me Kabi", minutes=2, notes={"name": "Kabi"})
    assert nova.their_name() == "Kabi"


@pytest.mark.parametrize(("noted", "kept"), [
    ("Meghana and the user broke up", "Meghana and they broke up"),
    ("The diet was for Meghana, and the user has resumed eating chicken",
     "The diet was for Meghana, and they have resumed eating chicken"),
    ("The user was rejected by Cisco", "They were rejected by Cisco"),
    ("A child wrote a letter to the user", "A child wrote a letter to them"),
    ("The user's sister called the user", "Their sister called them")])
def test_somebody_without_a_name_is_they(say, nova, noted, kept):
    say("quite a day, let me tell you about it", notes={"moment": {"summary": noted}})
    assert [m.summary for m in moments(nova)] == [kept]


def test_a_name_just_given_is_not_asked_for_before_it_is_noted(say, model):
    say("hey, I'm Kabir")                                   # the notes on it are not there yet
    say("my sister got into college today", minutes=1)
    assert "What should I call you" not in str(model.asked("reply")[-1])


def test_a_bare_name_counts_when_she_asked_for_it(say, nova):
    say("hey", reply="Hey. What should I call you?")
    say("Kabir", minutes=1, notes={"name": "Kabir"})
    assert nova.their_name() == "Kabir"


def test_the_people_in_the_examples_are_not_them(say, nova):
    """A real run gave a student "Works at a bakery" and "Lives with cousin Tara", straight out of the Keeper's prompt."""
    say("it helps my head, running I mean", notes={
        "facts": ["Works at a bakery", "Lives with cousin Tara", "Runs in the mornings"],
        "moment": {"summary": "Last day at the bakery after six years, cried in the car", "importance": 5},
        "life_event": {"title": "Left the bakery after six years", "kind": "career_transition"}})
    assert facts(nova) == ["Runs in the mornings"]
    assert moments(nova) == [] and nova.longitudinal.life_events() == []
    say("started at a bakery today, up at 4", days=1, session="s2", notes={"facts": ["Works at a bakery"]})
    assert "Works at a bakery" in facts(nova)


def test_two_facts_in_a_sentence_can_change_one_at_a_time(say, nova, model):
    say("second year, information science, living in the hostel", notes={
        "facts": ["Is in second year of information science, lives in the hostel", "Is new to Nova"]})
    say("got a flat in Kuvempunagar", days=240, session="s2", notes={"facts": ["Lives in Kuvempunagar"]})
    assert facts(nova) == ["Is in second year of information science", "Lives in Kuvempunagar"]
    say("hey", days=241, session="s3")
    assert "Is in second year of information science (told you" in model.last_brief


def test_what_hurt_matters_even_when_the_note_says_little(say, nova):
    say("Meghana and I broke up", reading={"primary_label": "sadness", "valence": -0.9, "arousal": 0.7},
        notes={"news": "Broke up with Meghana"})
    assert moments(nova)[0].importance_score > 0.75


def test_one_thing_told_in_two_messages_is_one_moment(say, nova):
    say("Meghana and I broke up", notes={"moment": {"summary": "Broke up with girlfriend Meghana", "importance": 5}})
    say("she texted, we finally broke up", minutes=2, notes={"moment": {"summary": "Broke up with girlfriend Meghana finally"}})
    assert [m.summary for m in moments(nova)] == ["Broke up with girlfriend Meghana finally"]
    assert len(moments(nova)[0].source_message_ids) == 2 and moments(nova)[0].importance_score == 1.0
    say("we broke up", days=300, session="s2", notes={"moment": {"summary": "Broke up with Meghana"}})
    assert len(moments(nova)) == 2, "another time is another thing"


def test_a_question_about_the_world_says_nothing_about_them(say, nova):
    say("is 7B enough for a chatbot?", notes={"facts": ["Is interested in chatbots"]})
    say("why am I so bad at mornings? I work nights", minutes=1, notes={"facts": ["Works nights"]})
    assert facts(nova) == ["Works nights"]


def test_nothing_is_read_into_small_talk(say, model):
    say("ok")
    say("haha", minutes=1)
    assert not model.asked("notes")


def test_unreadable_notes_cost_nothing(say, nova):
    turn = say("my brother moved to Dubai last month", notes={"facts": {"a": 1}, "people": [3], "moment": "x"})
    assert turn.response_text and facts(nova) == [] and moments(nova) == []


def test_people_are_kept_with_who_they_are(say, model, client):
    say("my sister Priya got engaged", notes={"people": [{"name": "Priya", "relation": "sister", "note": "Got engaged"}]})
    say("priya called", days=2, session="s2")
    assert "Priya (sister): Got engaged" in model.last_brief
    [person] = client.get("/people").json()
    assert person["display_name"] == "Priya" and person["role"] == "sister"


def test_what_helps_and_upsets_reaches_the_next_reply(say, model):
    say("when I'm low just listen. and don't bring up my ex", notes={
        "helps": ["Being listened to without advice"], "upsets": ["Mentioning their ex"]})
    say("hey", days=1, session="s2")
    assert "What helps them: Being listened to without advice" in model.last_brief
    assert "Avoid: Mentioning their ex" in model.last_brief


def test_dates_come_from_their_words_not_the_models_arithmetic(say, nova):
    say("interview on wednesday, terrified", notes={
        "ongoing": [{"what": "Interview on Wednesday", "stressful": True}],
        "follow_up": {"about": "Their interview", "date": "2027-03-01"}})
    [thread] = nova.threads.get_all()
    assert nova.clock.today(thread.follow_up_due_at).isoformat() == "2026-12-23"


def test_nova_asks_how_it_went_once(say, model, friends):
    say("interview on wednesday, terrified", notes={"follow_up": {"about": "Their interview at Razorpay", "date": "2026-12-23"}})
    say("hey", days=3, session="s2")
    assert "you don't know how it went: Their interview at Razorpay" in model.last_brief
    say("fine", days=3, minutes=2, session="s2")
    assert "you don't know how it went" not in model.last_brief


def test_the_memory_log_can_be_checked(say, client):
    say("I moved to Pune", notes={"facts": ["Lives in Pune"]})
    assert client.get("/memory/integrity").json() == {
        "status": "INTACT", "audit_chain_ok": True, "privacy_chain_ok": True, "safety_chain_ok": True}


def test_tampering_with_the_log_shows(say, nova, client):
    say("I moved to Pune", notes={"facts": ["Lives in Pune"]})
    with nova.session_factory() as s:
        row = s.query(m.MemoryAudit).first()
        row.payload = {**row.payload, "reason": "something else"}
        s.commit()
    assert client.get("/memory/integrity").json()["status"] == "TAMPER_DETECTED"
