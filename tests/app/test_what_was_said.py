"""Found by talking to it over five months: notes that were never said, and errands that were only talked about."""
from datetime import timedelta

from api.outreach import say_first
from tests.app.conftest import NOON


def _facts(nova) -> list[str]:
    return [f.statement for f in nova.memories.active_semantic(nova.default_user_id)]


def _people(nova) -> dict:
    graph = nova.people.load_graph(nova.default_user_id)
    return {n.display_name: n.relationship_subtype for n in graph.nodes.values()} if graph else {}


def test_a_question_to_nova_leaves_nothing_behind(say, model, nova):
    say("what's my locker code?", reply="Your locker code is 12345.", notes={
        "facts": ["My locker code is 12345"], "moment": {"summary": "Asked about the locker code"}})
    assert _facts(nova) == [] and nova.memories.active_episodic(nova.default_user_id) == []


def test_what_upsets_them_is_only_what_they_said_does(say, nova):
    say("can you email Asha for me", notes={"upsets": ["Settling fights with email"], "helps": ["Emailing Asha"]})
    say("don't tell me i did my best", session="s2", notes={
        "upsets": ["Being told they did their best"], "news": "Feels they did their best for the patient"})
    mind = nova.memories.load_uwm(nova.default_user_id).psychological_model
    assert [t.description for t in mind.known_triggers] == ["Being told they did their best"]
    assert not mind.preferred_support_style
    assert nova.memories.active_episodic(nova.default_user_id) == []


def test_they_are_not_one_of_their_own_people_and_a_corrected_name_is_one_person(say, nova):
    say("i'm Ananya", notes={"name": "Ananya", "people": [{"name": "Ananya", "relationship": "", "note": "Says hello"}]})
    say("my brother Rohit has exams", notes={"people": [{"name": "Rohit", "relationship": "family", "note": "Has exams"}]})
    say("rohit got 640!!", notes={"people": [{"name": "Rohit", "relationship": "friend", "note": "Got 640"}]})
    say("my best friend Isha got engaged", notes={"people": [{"name": "Isha", "relationship": "close friend", "note": "Engaged"}]})
    say("typo, her name is Asha not Isha", notes={})
    assert _people(nova) == {"Rohit": "brother", "Asha": None}
    graph = nova.people.load_graph(nova.default_user_id)
    assert next(n for n in graph.nodes.values() if n.display_name == "Rohit").relationship_type == "family_immediate"


def test_a_note_and_a_cancelled_reminder_happen(say, client):
    say("note that the locker code is 4417")
    say("remind me tomorrow to take the laundry out")
    say("remind me next tuesday to renew my nursing licence")
    say("actually cancel the licence reminder")
    kinds = client.get("/tools/records/reminders").json()
    assert [r["text"] for r in kinds] == ["take the laundry out"]
    assert [r["text"] for r in client.get("/tools/records/notes").json()] == ["the locker code is 4417"]


def test_a_short_question_about_the_past_is_searched_by_itself(say, model):
    say("lost a patient last night", notes={"moment": {"summary": "Lost a patient at the hospital", "importance": 4}})
    say("ran two km today", days=1, session="s2", reply="How is the running going?",
        notes={"moment": {"summary": "Ran two km, running is going well", "importance": 4}})
    turn = say("do you remember the patient?", days=1, minutes=1, session="s2")
    assert "patient" in turn.recalled_memories[0].memory.summary


def test_places_and_strangers_are_not_their_people_and_a_story_does_not_change_who_someone_is(say, nova):
    say("my best friend Asha rang", notes={"people": [{"name": "Asha", "relationship": "close friend", "note": "Rang"}]})
    say("Asha is engaged!!", notes={"people": [{"name": "Asha", "relationship": "partner", "note": "Engaged"}]})
    say("i quit Manipal and lost a patient", notes={"people": [
        {"name": "Manipal", "relationship": "", "note": "Old workplace"}, {"name": "Patient", "relationship": "", "note": "Old"}]})
    graph = nova.people.load_graph(nova.default_user_id)
    assert {n.display_name: n.relationship_type for n in graph.nodes.values()} == {"Asha": "close_friend"}


def test_a_name_and_a_plea_are_kept_when_the_model_half_notes_them(say, nova):
    say("i'm Ananya", notes={"facts": ["Name is Ananya"]})
    say("don't tell me i did my best", session="s2", notes={})
    assert nova.their_name() == "Ananya"
    mind = nova.memories.load_uwm(nova.default_user_id).psychological_model
    assert [t.description for t in mind.known_triggers] == ["""They said: "don't tell me i did my best\""""]


def test_old_words_do_not_outrank_what_is_true_now(say, model):
    say("i work nights at Manipal", notes={"facts": ["Works at Manipal"]})
    say("i left Manipal, at Apollo now", days=1, session="s2", notes={"changed": [{"id": "F1", "now": "Works at Apollo"}]})
    say("where do i work?", days=40, session="s3")
    assert "nights at Manipal" not in model.last_brief
    say("what did i say about work?", days=41, session="s4")
    assert "how things are now" in model.last_brief and "nights at Manipal" in model.last_brief


def test_a_goal_stopped_for_now_is_paused_and_one_given_up_is_dropped(say, model, nova):
    model.goal = {"about": "new", "title": "Run a 10k", "sure": 0.9}
    say("i want to run a 10k")
    model.goal = {"about": "G1", "progress": "dropped", "sure": 1}
    say("stopped the 10k run, knee's bad")
    def status():
        return [g.status for g in nova.goals.load_by_status(["active", "paused", "abandoned"])]

    assert status() == ["paused"]
    say("giving up on run a 10k")
    assert status() == ["abandoned"]


def test_their_name_is_not_in_what_the_journal_is_written_from(say, model, nova):
    from api.records import narrator
    say("i'm Dev", notes={"name": "Dev"})
    narrator(nova)("You are Nova, writing in the journal", [], "- 22 Dec: Dev teaches maths\n- 23 Dec: Dev's mum is ill")
    prompt = model.asked("journal")[-1][2]
    assert "Dev" not in prompt and "you teaches maths" in prompt and "your mum is ill" in prompt


def test_a_change_they_did_not_spell_out_ends_the_old_fact(say, model, nova):
    say("i work nights", notes={"facts": ["Works night shifts"]})
    say("i want to run a 10k", notes={"facts": ["Wants to run a 10k"]})
    model.over = ["F1", "F2"]
    say("nothing much today")
    assert len(_facts(nova)) == 2 and not model.asked("over"), "nothing in it sounds like a change"
    model.over = ["F1"]
    say("day shifts from this week, finally")
    assert _facts(nova) == ["Wants to run a 10k"]
    assert [f.statement for f in nova.memories.ended_semantic(nova.default_user_id)] == ["Works night shifts"]


def test_advice_about_people_only_when_they_ask(say, model):
    model.reading = {"valence": -0.3, "topic_domain": "relationships", "needs_advice": True}
    assert say("do you love me?").conversation_mode == "emotional_support"
    assert say("how do i tell my mum?", session="s2").conversation_mode == "social_coaching"


def test_she_says_she_loves_them_only_when_they_ask(say, model):
    model.reply = "Yes, I love you. Tell me about your day."
    assert say("do you love me?").response_text.startswith("Yes, I love you.")
    assert "I love you" not in say("long day today", session="s2").response_text
    assert "I love you" not in say("my friend asked do you love me and i froze", session="s3").response_text


def test_she_says_it_back(say, model):
    model.reply = "Love you too. I love you."
    assert say("i love you").response_text.startswith("Love you too")
    assert "I love you." not in say("i love your idea", session="s2").response_text


def test_a_detail_of_an_example_is_not_theirs(say, model):
    model.reply = "Hey you. So, did you take the one with the balcony?"
    assert say("hey").response_text == "Hey you."
    assert "balcony" in say("the flat has a balcony", session="s2").response_text


def test_bad_news_brings_back_what_it_answers_to_in_other_words(say, model):
    say("at the nets every morning", notes={"moment": {"summary": "Has been at the nets every morning", "importance": 5}})
    model.bears = ["M1"]
    say("lost again", days=20, session="s2")
    assert not model.asked("bearing"), "nothing low about it as read"
    say("lost again", days=21, session="s3", reading={"primary_label": "sadness", "valence": -0.7})
    assert "at the nets every morning" in model.last_brief


def test_she_never_claims_a_reminder_that_was_not_saved(say, model, nova):
    model.reply = "Reminder set. I'll remind you then."
    said = say("dont forget the bill for me").response_text
    assert said.startswith("I haven't saved a reminder")
    say("remind me day after tomorrow 11am to pay the bill", session="s2")
    assert [r.text for r in nova.records.open("reminder")] == ["pay the bill"]


def test_more_ways_of_asking_to_be_reminded(say, nova):
    say("ping me at 9 tonight to send the form")
    say("note: the gate code is 2211", session="s3")
    say("you never remind me of anything good", session="s4")
    assert sorted(r.text for r in nova.records.open("reminder")) == ["send the form"]
    assert [r.text for r in nova.records.open("note")] == ["the gate code is 2211"]


def test_a_polite_title_is_not_family(say, nova):
    say("my supplier is Iqbal bhai", notes={"people": [{"name": "Iqbal bhai", "relationship": "family", "note": "Supplier"}]})
    say("my chota bhai is Sameer", session="s2", notes={"people": [{"name": "Sameer", "relationship": "family", "note": "Brother"}]})
    kinds = {n.display_name: n.relationship_type for n in nova.people.load_graph(nova.default_user_id).nodes.values()}
    assert kinds == {"Iqbal bhai": "unknown", "Sameer": "family_immediate"}


def test_dont_let_me_forget_to_is_a_reminder(say, nova):
    say("don't let me forget to order the cake tomorrow at 7pm")
    assert [r.text for r in nova.records.open("reminder")] == ["order the cake"]


def test_no_cheer_before_sad_news(say, model):
    model.reply = "YES. That is a long time to carry it."
    said = say("my husband passed away four years ago today", reading={"primary_label": "sadness", "valence": -0.8})
    assert not said.response_text.startswith("YES")


def test_their_name_filed_as_a_person_is_still_theirs(say, nova):
    say("i'm nina, i cook for a living", notes={"people": [{"name": "Nina", "relationship": "acquaintance", "note": "Cook"}]})
    assert nova.their_name() == "Nina"
    assert nova.people.load_graph(nova.default_user_id) is None or not nova.people.load_graph(nova.default_user_id).nodes


def test_being_told_she_is_wrong_is_owned(say, model):
    say("you got that wrong")
    assert "Own it in a few words" in model.last_brief


def test_a_lasting_fact_filed_only_as_a_moment_is_asked_about_again(say, model, nova):
    model.lasting = ["Has a daughter called Zoya", "Works as a night nurse"]
    say("we have a daughter, Zoya", notes={"moment": {"summary": "Talked about Zoya", "importance": 3}})
    assert _facts(nova) == ["Has a daughter called Zoya"], "a sentence with none of their words in it is not theirs"
    say("what a long day", session="s2")
    assert len(model.asked("lasting")) == 1, "nothing lasting is stated"


def test_a_memory_just_used_is_not_brought_up_again(say, model):
    say("the panna cotta split tonight", notes={"moment": {"summary": "The panna cotta split", "importance": 4}})
    low = {"primary_label": "sadness", "valence": -0.8}
    model.bears = ["M1"]
    say("rough one again", days=10, session="s2", reading=low)
    assert "panna cotta split" in model.last_brief
    say("another rough one", days=12, session="s3", reading=low)
    assert "panna cotta split" not in model.last_brief
    say("rough night again", days=30, session="s4", reading=low)
    assert "panna cotta split" in model.last_brief


def test_a_reminder_is_not_also_followed_up(say, nova):
    say("remind me on friday to call the landlord",
        notes={"follow_up": [{"about": "Calling the landlord", "date": "2030-01-04"}]})
    assert not nova.threads.get_all()


def test_asking_what_they_do_is_not_asking_for_advice(say, model):
    say("what do i do for work again?")
    assert "They asked what to do" not in model.last_brief
    say("what should i do for her birthday?", session="s2")
    assert "They asked what to do" in model.last_brief


def test_years_somewhere_are_a_lasting_fact(say, model, nova):
    model.lasting = ["Worked at the plant for eleven years"]
    say("got laid off this morning. eleven years at the plant")
    assert _facts(nova) == ["Worked at the plant for eleven years"]


def test_two_vague_words_are_not_kept_as_a_memory(say, nova):
    say("rough shift", notes={"news": "Had a rough shift"})
    assert not nova.memories.active_episodic(nova.default_user_id)


def test_not_knowing_what_to_say_to_someone_asks_for_help(say, model):
    say("i don't know what to say to her")
    assert "They asked what to do" in model.last_brief


def test_a_passer_by_described_is_not_a_person_in_their_life(say, nova):
    say("some drunk guy threw a kebab at my bus", notes={"people": [{"name": "drunk guy", "relationship": "", "note": ""}]})
    graph = nova.people.load_graph(nova.default_user_id)
    assert not graph or not graph.nodes


def test_asking_what_she_knows_is_not_asking_for_advice(say, model):
    say("am i still married?", reading={"needs_advice": True, "primary_intent": "seeking_advice"})
    assert "They asked what to do" not in model.last_brief


def test_a_day_that_has_gone_by_is_said_to_have(say, model):
    say("my daughter has a cello recital on the 14th", notes={"moment": {"summary": "Daughter has a recital on the 14th",
                                                                        "importance": 7}})
    model.bears = ["M1"]
    say("she wants to give up the cello recital stuff now", days=60, session="s2", reading={"valence": -0.7})
    assert "that day has passed" in model.last_brief


def test_a_question_about_their_own_life_is_answered_not_soothed(say, model):
    say("we married in june", notes={"facts": ["Married in June"]})
    say("am i still married?", session="s0", reading={"primary_label": "sadness", "valence": -0.6})
    assert "Answer it first" in model.last_brief and "This is hard on them" not in model.last_brief
    say("what should i do about my marriage?", session="s2")
    assert "Answer it first" not in model.last_brief


def test_a_change_told_in_passing_leaves_the_new_fact_and_not_the_old(say, model, nova):
    say("i drive nights", notes={"facts": ["Drives night routes"]})
    model.lasting, model.over = ["Drives day routes"], ["F1"]
    say("new route from monday, days not nights", session="s2")
    assert _facts(nova) == ["Drives day routes"]


def test_their_own_words_about_a_day_gone_by_say_so_too(say, model):
    say("my daughter has a cello recital on the 14th")
    for n in range(30):
        say(f"long day at work number {n}", days=n + 1, session=f"w{n}")
    say("what do you remember about my daughter's recital?", days=60, session="s2")
    assert 'recital on the 14th" (that day has passed)' in model.last_brief


def test_how_they_want_to_be_spoken_to_is_kept_in_their_words(say, model):
    say("when i'm stressed don't give me pep talks, just help me plan")
    say("i have so much on this week", session="s2")
    assert "don't give me pep talks" in model.last_brief


def test_a_complaint_about_someone_else_is_not_a_rule_for_her(say, model):
    say("my manager never gives me a straight answer and won't stop giving me extra shifts")
    say("long week", session="s2")
    assert 'They said: "my manager' not in model.last_brief


def test_making_up_counts_when_the_note_taker_names_nobody(say, nova):
    say("big fight with Kavya about the rent", notes={"people": [{"name": "Kavya", "relationship": "family", "note": "Fought"}]})
    say("Kavya and i made up", session="s2")
    assert {e.event_type for e in nova.people.recent_events(nova.default_user_id)} == {"conflict_onset", "conflict_resolution"}


def test_a_request_for_bullets_reaches_the_writer(say, model):
    say("use bullet points for this kind of thing")
    assert "without teasing" in model.last_brief
    say("what should i check first?", session="s2")
    assert "They like bullet points" in model.last_brief


def test_an_explanation_of_anything_is_not_chit_chat(say):
    reading = {"primary_intent": "seeking_information", "topic_domain": "other", "needs_advice": True}
    assert say("can you explain the difference between two kinds of wall?",
               reading=reading).conversation_mode == "technical_discussion"


def test_a_worry_about_being_gone_is_not_kept_as_a_memory(say, nova):
    say("everyone would be better off if i wasn't here", notes={"moment": {"summary": "Better off without them", "importance": 8}})
    assert not nova.memories.active_episodic(nova.default_user_id)


def test_a_comparison_in_a_note_is_not_who_they_are(say, nova):
    say("my sister Kavya moved in", notes={"people": [{"name": "Kavya", "relationship": "family", "note": "Moved in"}]})
    say("Kavya said i act like her mother", session="s2",
        notes={"people": [{"name": "Kavya", "relationship": "family", "note": "Said they act like her mother"}]})
    (node,) = nova.people.load_graph(nova.default_user_id).nodes.values()
    assert node.relationship_subtype == "sister"


def test_a_fact_that_changed_is_reworded_and_remembers_the_old_one(say, model, nova):
    say("i'm a junior architect", notes={"facts": ["Works as a junior architect at a firm in Pune"]})
    model.over, model.now = [], {"F1": "Works as project lead at a firm in Pune"}
    say("got promoted to project lead today", session="s2")
    assert "Works as project lead at a firm in Pune" in _facts(nova)


def test_no_more_bullets_is_heeded(say, model):
    say("use bullet points please")
    say("ok no more bullets, just talk", session="s2")
    say("what should i check first?", session="s3")
    assert "They like bullet points" not in model.last_brief


def test_asking_how_it_went_is_not_good_news(say):
    reading = {"primary_intent": "sharing_good_news", "primary_label": "joy", "valence": 0.7}
    assert say("how did my first exam go?", reading=reading).conversation_mode != "celebration"


def test_an_outcome_stays_tied_to_what_they_were_waiting_on(say, model, nova):
    say("my first licence exam is on friday", notes={"follow_up": [{"about": "First licence exam", "date": "2030-01-04"}]})
    (thread,) = nova.threads.get_all()
    say_first(nova, "How did the exam go?", f"thread-{thread.thread_id}", NOON + timedelta(days=8))
    say("i failed it", days=8, minutes=5, session="s2", notes={"moment": {"summary": "Failed it", "importance": 8}})
    for n in range(30):
        say(f"long day at work number {n}", days=9 + n, session=f"w{n}")
    say("how did my first licence exam go?", days=60, session="s3")
    assert "Failed it (this was about: First licence exam)" in model.last_brief
    nova.threads.delete(thread.thread_id)           # what forgetting that message does
    say("how did my first licence exam go?", days=90, session="s4")
    assert "this was about" not in model.last_brief
