"""Forgetting reaches everything that came from it, and proves it without repeating it."""
import json

import infra.db.models as m

SECRET = "failed the bar exam"
NOTES = {"facts": ["Failed the bar exam"], "ongoing": [{"what": "Hiding the bar exam result", "stressful": True}],
         "people": [{"name": "Meera", "relationship": "friend", "note": "Knows about the bar exam"}],
         "upsets": ["Being asked about the bar exam"], "helps": ["Not hearing about the bar exam"],
         "life_event": {"title": "Failed the bar exam", "kind": "career_transition"},
         "follow_up": {"about": "Retaking the bar exam", "date": "2027-02-01"},
         "moment": {"summary": "They failed the bar exam and told nobody", "topics": ["law"], "importance": 3}}


def everything(nova) -> str:
    """Every stored value, as text."""
    out = []
    with nova.session_factory() as s:
        from infra.db.base import Base
        for table in Base.metadata.sorted_tables:
            out += [f"{table.name}: {dict(row)}" for row in s.execute(table.select()).mappings()]
    return "\n".join(out).lower()


def traces(nova, word: str) -> list[str]:
    return [line.split(":")[0] for line in everything(nova).split("\n") if word in line]


def confess(say):
    say(f"I {SECRET} and nobody knows", notes=NOTES, reply="The bar exam is brutal. Who would you tell first?")
    say("bar exam again on my mind, failed it", days=1, session="s2", reply="Still the exam?")


def test_forgetting_a_memory_leaves_no_trace(say, nova, client):
    confess(say)
    assert "bar exam" in everything(nova)
    memory = client.get("/memory/audit").json()["episodic"][0]["memory_id"]
    receipt = client.delete(f"/memory/{memory}").json()["receipt"]
    left = [line for line in everything(nova) if "told nobody" in line]
    assert not left
    messages = client.get("/messages").json()
    assert messages[-1]["redacted"] and messages[-2]["redacted"]
    assert all(memory not in json.dumps(msg["echoes"]) for msg in messages)
    assert client.get(f"/memory/{memory}").status_code == 404
    checked = client.post("/memory/receipt", json={"receipt": receipt}).json()
    assert checked["genuine"] and checked["places"] >= 3
    assert not client.post("/memory/receipt", json={"receipt": receipt[:-4] + "AAAA"}).json()["genuine"]


def test_forgetting_an_exchange_takes_what_came_from_it(say, nova, client, model):
    model.goal = {"about": "new", "title": "Pass the bar exam", "why": "To prove Meera wrong", "sure": 0.95}
    say(f"I {SECRET} and only Meera knows. My goal is to pass the bar exam", notes=NOTES,
        reply="The bar exam is brutal.")
    assert set(traces(nova, "bar exam")) >= {"goal", "life_event", "semantic_memory", "episodic_memory", "social_graph"}
    first = client.get("/messages").json()[-1]["message_id"]
    assert client.delete(f"/messages/{first}").status_code == 200
    assert not traces(nova, "bar exam")
    say("what do you know about me?", minutes=5)
    assert client.delete(f"/messages/{first}").status_code == 404


def test_the_model_never_sees_a_forgotten_exchange(say, model, client):
    say(f"I {SECRET}", notes=NOTES, reply="Oh no, the bar exam.")
    client.delete(f"/messages/{client.get('/messages').json()[-1]['message_id']}")
    say("hey", minutes=3)
    system, history, prompt = model.asked("reply")[-1]
    assert "bar exam" not in system + str(history) + prompt


def test_forgetting_a_person(say, nova, client):
    say("Rohan borrowed my bike", notes={"people": [{"name": "Rohan", "relation": "friend", "note": "Borrowed their bike"}]})
    [person] = client.get("/people").json()
    assert client.delete(f"/people/{person['person_id']}?and_messages=true").status_code == 200
    assert not traces(nova, "rohan")


def test_correcting_a_memory_changes_what_comes_back(say, client, model):
    say("we went to Hampi for my birthday", notes={"moment": {
        "summary": "They went to Hampi for their birthday", "topics": ["travel"], "importance": 2}})
    memory = client.get("/memory/audit").json()["episodic"][0]["memory_id"]
    client.post(f"/memory/{memory}/correct", json={"correction_type": "edit", "new_content": "They went to Gokarna for their birthday"})
    turn = say("birthday trip to Gokarna was good", days=5, session="s2")
    assert "Gokarna" in turn.recalled_memories[0].memory.summary
    assert client.post(f"/memory/{memory}/correct", json={"correction_type": "edit", "new_content": " "}).status_code == 422


def test_a_kept_memory_never_fades(say, client):
    say("first day at the new job", notes={"moment": {"summary": "First day at the new job", "topics": ["work"], "importance": 1}})
    memory = client.get("/memory/audit").json()["episodic"][0]["memory_id"]
    assert client.post(f"/memory/{memory}/correct", json={"correction_type": "anchor"}).json()["kept_for_good"]


def test_what_nova_knows_can_be_put_right(say, client, model):
    say("I'm Asha, I live in Pune, and teasing helps", notes={"name": "Asha", "facts": ["Lives in Pune"], "helps": ["Being teased out of it"]})
    known = client.get("/knowledge").json()
    assert known["name"] == "Asha" and known["helps"] == ["Being teased out of it"]
    fact = known["facts"][0]["memory_id"]
    assert client.put(f"/knowledge/facts/{fact}", json={"text": "Lives in Mysuru"}).status_code == 204
    client.put("/knowledge/name", json={"name": "Ash"})
    client.delete("/knowledge/helps")
    client.post("/knowledge/facts", json={"text": "Never drinks coffee"})
    say("hey", days=1, session="s2")
    brief = model.last_brief
    assert "Lives in Mysuru" in brief and "Pune" not in brief and "Ash's companion" in brief
    assert "Never drinks coffee" in brief and "teased" not in brief
    assert client.delete(f"/knowledge/facts/{fact}").status_code == 200
    assert client.delete(f"/knowledge/facts/{fact}").status_code == 404


def test_take_it_all_away_bring_it_back_or_have_none_of_it(say, nova, client):
    say("I'm Asha and I live in Pune", notes={"name": "Asha", "facts": ["Lives in Pune"]})
    export = client.get("/export")
    assert "attachment" in export.headers["content-disposition"] and "Lives in Pune" in export.text
    assert client.post("/import", files={"file": ("e.json", export.content)}).status_code == 409
    assert client.post("/wipe", json={"confirm": "yes"}).status_code == 422
    assert client.post("/wipe", json={"confirm": "Forget everything"}).status_code == 204
    assert client.get("/messages").json() == [] and "pune" not in everything(nova)
    assert client.get("/knowledge").json()["nova_believes"], "she is still herself"
    assert client.post("/import", files={"file": ("e.json", b"[1,2]")}).status_code == 422
    assert client.post("/import", files={"file": ("e.json", export.content)}).status_code == 200
    assert client.get("/knowledge").json()["name"] == "Asha" and len(client.get("/messages").json()) == 2
    with nova.session_factory() as s:
        assert s.query(m.ConversationMessage).count() == 2
    client.post("/knowledge/facts", json={"text": "Never drinks coffee"})
    assert client.get("/memory/integrity").json()["status"] == "INTACT", "a new life is not tampering"


def test_a_locked_copy_opens_only_with_its_passphrase(say, client):
    say("I'm Asha and I live in Pune", notes={"name": "Asha", "facts": ["Lives in Pune"]})
    assert client.post("/export", json={"passphrase": "short"}).status_code == 422
    locked = client.post("/export", json={"passphrase": "rain on a tin roof"})
    assert "attachment" in locked.headers["content-disposition"] and "Pune" not in locked.text
    client.post("/wipe", json={"confirm": "forget everything"})
    copy = {"file": ("e.json", locked.content)}
    assert client.post("/import", files=copy).status_code == 423
    assert client.post("/import", files=copy, data={"passphrase": "rain on a tin rooft"}).status_code == 423
    assert client.post("/import", files=copy, data={"passphrase": "rain on a tin roof"}).status_code == 200
    assert client.get("/knowledge").json()["name"] == "Asha"


def test_nothing_the_user_does_looks_like_tampering(say, nova, client):
    say(f"I {SECRET}", notes=NOTES, reply="Oh no.")
    say("Rohan has my bike", minutes=5, notes={"people": [{"name": "Rohan", "relationship": "friend", "note": "Has the bike"}],
                                              "ongoing": [{"what": "Bike is with Rohan", "stressful": False}]})
    memory = client.get("/memory/audit").json()["episodic"][0]["memory_id"]
    person = client.get("/people").json()[-1]["person_id"]
    known = client.get("/knowledge").json()
    for call in (lambda: client.post(f"/memory/{memory}/correct", json={"correction_type": "edit", "new_content": "Another"}),
                 lambda: client.delete(f"/people/{person}"),
                 lambda: client.delete(f"/knowledge/ongoing/{known['ongoing'][0]['situation_id']}"),
                 lambda: client.delete(f"/knowledge/facts/{known['facts'][0]['memory_id']}"),
                 lambda: client.delete(f"/memory/{memory}"),
                 lambda: client.delete(f"/messages/{client.get('/messages').json()[1]['message_id']}")):
        assert call().status_code == 200
        assert client.get("/memory/integrity").json()["status"] == "INTACT"


def test_many_hands_writing_at_once_keep_one_chain(nova):
    from concurrent.futures import ThreadPoolExecutor

    from backend.layer2_memory.audit import AuditEvent, AuditEventType
    from tests.app.conftest import NOON
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda n: nova.audit.append(AuditEvent(
            event_type=AuditEventType.MEMORY_CREATED, timestamp=NOON, reason=f"r{n}")), range(40)))
    assert nova.audit.verify()
