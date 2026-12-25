"""What Nova keeps, how it changes, and how it comes back."""
from datetime import datetime, timedelta

import infra.db.models as m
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


def test_consolidation_and_time_never_lose_an_important_moment(say, nova, monkeypatch):
    say("dad's surgery went fine", notes={"moment": {
        "summary": "Their dad's surgery went fine and they cried with relief", "topics": ["family"], "importance": 5}})
    for months in range(1, 25):
        when = NOON + timedelta(days=30 * months)
        monkeypatch.setattr(consolidation_job, "datetime", type("D", (datetime,), {"now": staticmethod(lambda tz=None, w=when: w)}))
        consolidation_job.run(nova)
    turn = say("dad's surgery, remember the relief? I cried", days=730, session="s9")
    assert turn.recalled_memories, "two years on it should still be there"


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
