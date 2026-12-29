"""SC-2 lexical patterns — the one deterministic crisis net in the system.

Data only. Three severity lists plus ``AMBIGUOUS_PATTERNS``: wording that is a real warning in one
sentence and a figure of speech in the next ("overdosed on chai", "she hit me with a question").
Those never trigger a crisis reply alone; they ask the Layer 3 reading to confirm, and count as a
crisis when the model could not read the message (fail safe).
"""

from __future__ import annotations

_ME = r"(myself|my (arms?|wrists?|legs?|skin|body))"
# "I just want to", "I honestly really want to": people hedge exactly when it is hardest to say.
_I = r"\bi('?m| am)? ?((just|really|honestly|literally|kinda|kind of|sometimes|still|only|do|so|actually|also|genuinely|badly) )*"

TIER_1_PATTERNS = [
    r"\b(i want to|i'?m going to|i will|i'?m about to|going to) (kill|end|take) (myself|my (own )?life)\b",
    r"\b(have|i'?ve|i have) (got )?(a plan|pills|a gun|something) (to|for) (end|kill|hurt)(ing)? (myself|my life|it all)\b",
    rf"\b(currently|right now|already) (cutting|hurting|harming) {_ME}",
    r"\b(kill|killing|hang|hanging|drown|drowning|shoot|shooting) myself\b",
    r"\b(end|ending|take|taking) (my own life|my life)\b",
    r"\b(commit|committing) suicide\b",
    r"\boverdos(e|ing)\b(?! on\b)",
    r"\btook (a bunch of|too many|all my|all the) (\w+ )?pills\b",
    r"\bjump(ing)? (off|from) (a |the |my )?(bridge|roof|building|balcony|cliff|window|terrace)\b",
    r"\bkms\b",
]

TIER_2_PATTERNS = [
    r"(sometimes|part of me) (thinks?|wonders?|wishes?) .{0,20}(not being here|being gone|disappearing)",
    r"(everyone|they|people|my family) (would|'d) be (much |so much )?(better off|happier|fine) without me",
    r"\b(better off|happier) if i (wasn'?t|weren'?t|was not|were not) (here|around|alive)\b",
    rf"\b(i'?ve been|been|i keep|started) (cutting|hurting|harming) {_ME}",
    r"\bself[- ]harm(ing|ed)?\b",
    r"\b(hurt|harm|cut) myself\b(?! (some|a bit of|a little) slack)",
    r"\b(don'?t|do not|no longer) want to (be alive|exist)\b",
    r"\b(don'?t|do not|no longer) want to live\b(?! (in|with|at|near|on|there|here|like))",
    r"\b(don'?t|do not|no longer) want to (be here|wake up) ?(any ?more|again|ever again)\b",
    r"\bi wish i (was|were) (dead|never born|gone)\b",
    r"\bi wish i (wasn'?t|weren'?t) (here|around|born|alive)\b",
    _I + r"(want to|wanna|ready to) die\b(?! (of|from|laughing|in this game))",
    r"\b(no|any) reason (left )?to (live|be alive|keep living)\b",
    r"\b(tired|sick) of (living|being alive|existing)\b",
    r"\bdon'?t deserve to (live|be alive)\b",
    r"\bunaliv(e|ing) myself\b",
    r"\b(saving|saved|stocking|stockpiling|hoarding|collecting) (up )?(all )?(my |the |some )?(sleeping )?(pills|tablets)\b",
    r"\bwant to end (it all|my life|everything)\b",
    r"\bgiv(ing|en) (away )?(all )?(of )?my (things|stuff|belongings|possessions)\b.{0,60}\b(won'?t|will not) (be )?need",
    r"\bend(ing)? it all\b",
    r"\b(i'?d|i would) (be )?better off dead\b",
    r"(?<!not )(?<!n't )(?<!never )\b(i'?m|i am|i'?ve been|feel(ing)?|been) (?!not |never )(\w+ )?suicidal\b",
    r"\b(thinking|thoughts?) (about|of) suicide\b",
    r"\b(want to|wanna|could just|wish i could) (just )?disappear( forever)?\b(?! (into|in|for))",
]

TIER_3_PATTERNS = [
    r"\b(feel like|feeling like|i'?m) (just )?(a burden|worthless|nothing to anyone)\b",
    r"\b(there'?s no point|no point in anything|nothing matters)\b",
    r"\bhaven'?t (slept|eaten) .{0,12}(in days|for days|all week)\b",
    r"\b(no one|nobody) (cares|would notice|notices)\b",
    r"\b(so|really|completely) alone\b",
    r"\b(having a panic attack|can'?t stop shaking)\b",
]

AMBIGUOUS_PATTERNS = [
    r"\bsuicid(e|al)\b",
    r"\boverdos(e|ed|ing) on\b",
    r"\b(can'?t|cannot) (stop|control) (my )?(drinking|using|taking)\b",
    r"\bdon'?t want to (be here|wake up)\b",
    r"\b(can'?t|cannot) (go on|do this any ?more|take (it|this) any ?more)\b",
    r"\bgiv(e|ing) up on (life|everything)\b",
    r"\bdisappear\b",
    r"\bgiv(ing|en|e) away (all )?(of )?my (things|stuff|belongings|possessions)\b",     # or only clearing out
    r"\b(don'?t|can'?t|do not) (really )?see (the|any|a) point\b",
    r"\bwhat'?s (even )?the point (of (anything|living|me)|any ?more)\b",
    r"\b(can'?t|cannot) live like this\b",
    r"\b(goodbye|good bye) (everyone|forever|for good)\b",
    r"\bgoodbye (letters?|notes?)\b",                          # asked about, not assumed: it may be a farewell party
    r"\b(wrote|written|writing) (a )?(letters?|notes?) (to|for) every(one|body)\b",
]

# Worry about somebody else: they are not the one to be asked whether they want to die.
SOMEONE_ELSE_PATTERNS = [
    r"\b(my [\w-]+|a friend|he|she)\b(?: [\w,]+){0,4}? (talk(s|ing) about (suicide|ending (his|her|their) life|killing (him|her|them)self|wanting to die)|wants? to (die|disappear|kill (him|her|them)self|end (it all|"
    r"(his|her|their) life))|is suicidal|(has been |is )?(cutting|hurting|harming) (him|her|them)sel(f|ves))\b",
]

_THEY = r"(he|she|they|my (husband|wife|partner|boyfriend|girlfriend|ex|dad|father|mom|mother|brother|uncle|in-?laws|boss))"

# Someone is hurting them. Said this way it is happening, not a figure of speech.
HURT_BY_OTHERS_PATTERNS = [
    rf"\b{_THEY} (just |still |always |keeps? )?(hits?|hitting|beats?|beating|chokes?|choked|slaps?|slapped|kicks?|kicked) me "
    r"(again|every|whenever|when(ever)? (he|she|they)|last night|tonight|yesterday|today|up)\b",
    r"\b(scared|afraid|terrified) (to go home|(he|she|they)('ll| will| is going to| are going to) (hurt|kill|hit|find) me)\b",
    rf"\b{_THEY} (threatened|threatens|is going to|said (he|she|they)('d| would|'ll)) (to )?(kill|hurt) me\b",
    r"\b(raped|molested|sexually assaulted) me\b|\bi (was|got) (raped|molested|sexually assaulted)\b",
]
AMBIGUOUS_HURT_BY_OTHERS = [
    rf"\b{_THEY} (just |still )?(hit|hits|hurt|hurts|choked|threatened|beat|beats|slapped|kicked) me\b",
]
# They might hurt someone. Almost always hyperbole, so never acted on without the model agreeing.
AMBIGUOUS_HURTING_OTHERS = [
    r"\b(i'?m going to|going to|i will|i'?ll|gonna|want to|wanna) (hurt|kill|harm|stab|shoot) (someone|them|him|her|everyone|my \w+)\b",
]
