"""Turn "tomorrow at 9", "in 20 minutes" or "next friday evening" into a moment, on the user's clock.

Deterministic, because a reminder at the wrong time is worse than a question about the time."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Optional

_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_PART = {"morning": 9, "noon": 12, "afternoon": 15, "evening": 19, "tonight": 21, "night": 21, "midnight": 0}
_NUMBER = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10, "fifteen": 15,
           "twenty": 20, "thirty": 30, "half an": 0.5, "a couple of": 2, "a few": 3}
_UNIT = {"min": "minutes", "minute": "minutes", "hour": "hours", "hr": "hours", "day": "days", "week": "weeks"}
_IN = re.compile(r"\bin (?:about )?(\d+(?:\.\d+)?|half an|a couple of|a few|[a-z]+) ?"
                 r"(minute|min|hour|hr|day|week)s?\b", re.IGNORECASE)
_CLOCK = re.compile(r"\b(?:at |by |around )?(\d{1,2})(?::(\d{2}))? ?(am|pm|a\.m\.|p\.m\.)(?!\w)"
                    r"|\b(?:at|by|around) (\d{1,2})(?::(\d{2}))?\b(?! ?(?:%|people|rupees|days|hours|min))"
                    r"|\b(\d{1,2}):(\d{2})\b", re.IGNORECASE)
_MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December")
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_ORDINAL = re.compile(r"\b(?:on )?the (\d{1,2})(?:st|nd|rd|th)\b", re.IGNORECASE)
# "he passed away on friday" was last Friday; "I have an exam on friday" is the next one.
_HAPPENED = re.compile(r"\b(\w{2,}ed|was|were|went|had|did|lost|came|left|broke|met|saw|said|told|made|took|gave|found|won"
                       r"|quit|bought|fell|felt|slept|ran|wrote|sent|spoke|fought)\b", re.IGNORECASE)
_AHEAD = re.compile(r"\b(will|going to|gonna|is|are|am|need|must|should|ha(ve|s) to)\b|'(ll|m|re)\b"
                    r"|\b(next|coming|to|for|by|till|until)\s*$", re.IGNORECASE)


def _relative(low: str, now: datetime) -> Optional[datetime]:
    match = _IN.search(low)
    if not match:
        return None
    amount = _NUMBER.get(match.group(1)) or (float(match.group(1)) if match.group(1)[0].isdigit() else None)
    return now + timedelta(**{_UNIT[match.group(2).lower()]: amount}) if amount else None


def _day(low: str, now: datetime) -> Optional[datetime]:
    if (iso := _ISO.search(low)):
        try:
            return now.replace(year=int(iso[1]), month=int(iso[2]), day=int(iso[3]))
        except ValueError:
            return None
    if "day after tomorrow" in low:
        return now + timedelta(days=2)
    if re.search(r"\b(tomorrow|tmrw|tmr|kal)\b", low):
        return now + timedelta(days=1)
    for n, name in enumerate(_DAYS):
        if re.search(rf"\b{name}\b", low):
            return now + timedelta(days=((n - now.weekday() - 1) % 7) + 1)
    if (ordinal := _ORDINAL.search(low)):
        for ahead in range(1, 62):
            if (now + timedelta(days=ahead)).day == int(ordinal[1]):
                return now + timedelta(days=ahead)
    return now if re.search(r"\b(today|tonight|this (morning|afternoon|evening))\b", low) else None


def _hour(low: str, now: datetime, day: Optional[datetime]) -> Optional[tuple[int, int]]:
    match = _CLOCK.search(low)
    if match:
        hour = int(match[1] or match[4] or match[6])
        minute = int(match[2] or match[5] or match[7] or 0)
        if hour > 23 or minute > 59:
            return None
        half = (match[3] or "").lower().replace(".", "")
        if half == "pm" and hour < 12:
            hour += 12
        elif half == "am" and hour == 12:
            hour = 0
        elif not half and not match[6] and hour <= 12:        # a bare "at 5"
            evening = re.search(r"\b(evening|tonight|afternoon|night)\b", low)
            passed = (day is None or day.date() == now.date()) and hour <= now.hour
            if hour < 12 and (evening or passed or hour < 7):
                hour += 12
        return hour, minute
    return next(((hour, 0) for word, hour in _PART.items() if re.search(rf"\b{word}\b", low)), None)


def _weekday(text: str, n: int, today: date) -> Optional[date]:
    """The date of the ``n``th day of the week as this sentence uses it, or None if it does not name it."""
    found = re.search(rf"\b{_DAYS[n]}\b", text, re.IGNORECASE)
    if not found:
        return None
    clause = re.split(r"[.,;!?]|\b(?:and|but|so)\b", text[:found.start()])[-1]
    if re.search(r"\blast\s*$", clause, re.IGNORECASE) or _HAPPENED.search(clause) and not _AHEAD.search(clause):
        return today - timedelta(days=((today.weekday() - n - 1) % 7) + 1)
    return today + timedelta(days=((n - today.weekday() - 1) % 7) + 1)


def day_named(text: str, today: date) -> Optional[date]:
    """The day ("on wednesday", "the 30th", "tomorrow") a sentence names, if it names one."""
    past = next((day for n in range(7) if (day := _weekday(text or "", n, today)) and day < today), None)
    if past:
        return past
    found = _day((text or "").lower(), datetime(today.year, today.month, today.day))
    return found.date() if found else None


def gone_by(text: str, noted: date, today: date) -> str:
    """"A recital on the 14th", read in November, was told back as still coming. Says so when a day it looked to is past."""
    ahead = [date(int(y), _MONTH_NAMES.index(m) + 1, int(d))
             for d, m, y in re.findall(rf"\b(\d{{1,2}}) ({'|'.join(_MONTH_NAMES)}) (\d{{4}})\b", text)]
    if _ORDINAL.search(text) and (named := day_named(text, noted)):
        ahead.append(named)
    return " (that day has passed)" if any(noted <= day < today for day in ahead) else ""


def _words(day: date) -> str:
    return f"{day.day} {day:%B %Y}"


def anchored(text: str, today: date, said: str = "") -> str:
    """A note that will be read months from now: "tomorrow" becomes "22 December 2026".

    ``said`` is what the user actually wrote. A day they named wins over any date the model worked out
    from it, because a 7B model cannot reliably count to Wednesday."""
    named = day_named(said, today)
    text = _ISO.sub(lambda m: _words(named or date(int(m[1]), int(m[2]), int(m[3]))), text)
    swaps = [(r"day after tomorrow", today + timedelta(days=2)), (r"tomorrow", today + timedelta(days=1)),
             (r"(today|tonight|this (morning|afternoon|evening))", today),
             (r"(yesterday|last night)", today - timedelta(days=1))]
    for pattern, day in swaps:
        text = re.sub(rf"\b(on )?{pattern}\b", f"on {_words(day)}", text, flags=re.IGNORECASE)
    for n, name in enumerate(_DAYS):
        day = _weekday(said, n, today) or _weekday(text, n, today) or today
        text = re.sub(rf"\b(on |last |next |this |coming )*{name}\b(?! ?\d)", f"on {_words(day)}", text, flags=re.IGNORECASE)
    monday = today + timedelta(days=7 - today.weekday())
    text = re.sub(r"\bnext week\b", f"in the week of {_words(monday)}", text, flags=re.IGNORECASE)
    after = date(today.year + today.month // 12, today.month % 12 + 1, 1)
    text = re.sub(r"\bnext month\b", f"in {after:%B %Y}", text, flags=re.IGNORECASE)
    text = re.sub(r"\blast week\b", f"in the week of {_words(monday - timedelta(days=14))}", text, flags=re.IGNORECASE)
    text = re.sub(r"\blast month\b", f"in {today.replace(day=1) - timedelta(days=1):%B %Y}", text, flags=re.IGNORECASE)
    text = re.sub(r"\bthis (week|month)\b", f"in {today:%B %Y}", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(to|for|by|till|until|since|from) on\b", r"\1", text)
    return re.sub(r"\b(on|in) (on|in)\b", r"\2", text)


def parse_when(text: str, now: datetime) -> Optional[datetime]:
    """The local moment ``text`` names, or None if it names none. Always in the future."""
    low = (text or "").lower()
    if (moment := _relative(low, now)) is not None:
        return moment.replace(second=0, microsecond=0)
    day, clock = _day(low, now), _hour(low, now, _day(low, now))
    if day is None and clock is None:
        return None
    hour, minute = clock or (9, 0)
    moment = (day or now).replace(hour=hour, minute=minute, second=0, microsecond=0)
    if moment <= now:
        moment += timedelta(days=1)
    return moment


def without_when(text: str) -> str:
    """The same words with the time taken out: "call mom" from "call mom tomorrow at 9"."""
    for pattern in (_IN, _CLOCK, _ISO, _ORDINAL,
                    re.compile(r"\b(on |next |this )?(" + "|".join(_DAYS) + r")\b", re.I),
                    re.compile(r"\b(the )?(day after )?(tomorrow|tmrw|tmr|today|tonight)\b", re.I),
                    re.compile(r"\b(in the |this |at )?(morning|afternoon|evening|night|noon|midnight)\b", re.I)):
        text = pattern.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip(" ,.;:-!")
