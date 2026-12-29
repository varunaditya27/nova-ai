"""When a message looks back: does it ask Nova to remember, and about which stretch of time?

Deterministic. "How was my October?" names a month, not a topic, so no search by meaning can find it."""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import NamedTuple, Optional

_ASKS = re.compile(
    r"\b(remember|recall|remind me what|yaad hai|yaad h\b|did i (?:ever )?(?:tell|say|mention|talk)"
    r"|have i (?:ever|told|mentioned)"
    r"|i (?:told|mentioned|said) (?:to )?you|you (?:told|said)|what did (?:i|we|you)|when did (?:i|we)|where did (?:i|we)"
    r"|who (?:was|is) (?:that|the|my)|what (?:was|is|were) (?:that|the name|my|i|it called)|what'?s the name of (?:that|the)"
    r"|how (?:did|was|were) (?:i|my|we|that)"
    r"|(?:we|i) (?:talked|spoke|discussed)|last time)\b", re.IGNORECASE)
_PAST = re.compile(r"\b(was|were|had|did|felt|went|been|used to|back (?:in|then)|ago)\b", re.IGNORECASE)
_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december")
_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
# "Which area do I live in?" asks what she remembers without saying so. "Should I" and "how do I" ask for advice.
_ABOUT_THEM = re.compile(r"^(?!.*\b(should|can|could|would|how (do|can|should|would)) i\b)"
                         r"(?!.*\bwhat (do|should) i (do|say)\b)"
                         r"\W*(so |and |wait |hey )*(what|which|who|where|when|do|did|am|was|have) .*\b(i|my)\b.*\?",
                         re.IGNORECASE)
_COUNT = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "couple of": 2, "a couple of": 2,
          "few": 3, "a few": 3}
_AGO = re.compile(r"\b(\d+|a couple of|a few|couple of|few|a|one|two|three|four|five|six)"
                  r" (day|week|month|year)s? (?:ago|back)\b")
_MONTH = re.compile(r"\b(?:in|last|since|during|of|my|this|early|late|back in) (" + "|".join(_MONTHS) + r")(?: (\d{4}))?\b")


class Period(NamedTuple):
    start: date
    end: date                            # inclusive
    name: str


_REACHES_BACK = re.compile(r"\b(that|told|said|say|mention\w*|remember|recall|name|yaad)\b", re.IGNORECASE)


def about_back_then(text: str) -> bool:
    """"where do i work?" is about now, and an old message handed over beside it named the job they had left."""
    return bool(_PAST.search(text or "") or _REACHES_BACK.search(text or ""))


def asks_to_remember(text: str) -> bool:
    return bool(_ASKS.search(text or "") or _ABOUT_THEM.match(text or ""))


def _month(year: int, month: int) -> Period:
    start = date(year, month, 1)
    after = date(year + month // 12, month % 12 + 1, 1)
    return Period(start, after - timedelta(days=1), f"{start:%B %Y}")


def _around(day: date, unit: str, name: str) -> Period:
    """"Three weeks ago" is not a day; it is around then."""
    slack = {"day": 0, "week": 3, "month": 12, "year": 45}[unit]
    return Period(day - timedelta(days=slack), day + timedelta(days=slack), name)


def period(text: str, today: date) -> Optional[Period]:
    """The past stretch of time a message looks back at, if it names one. "I'm going in March" does not."""
    low = (text or "").lower()
    if not (_PAST.search(low) or asks_to_remember(low)):
        return None
    monday = today - timedelta(days=today.weekday())
    if re.search(r"\byesterday\b|\blast night\b", low):
        return Period(today - timedelta(days=1), today - timedelta(days=1), "yesterday")
    if "last week" in low:
        return Period(monday - timedelta(days=7), monday - timedelta(days=1), "last week")
    if "last month" in low:
        before = today.replace(day=1) - timedelta(days=1)
        return _month(before.year, before.month)
    if "last year" in low:
        return Period(date(today.year - 1, 1, 1), date(today.year - 1, 12, 31), "last year")
    if re.search(r"\bthis year\b|\bmy year\b|\bthe year\b", low):
        return Period(date(today.year, 1, 1), today, "this year")
    if (ago := _AGO.search(low)):
        count = int(ago[1]) if ago[1].isdigit() else _COUNT[ago[1]]
        days = {"day": 1, "week": 7, "month": 30, "year": 365}[ago[2]] * count
        return _around(today - timedelta(days=days), ago[2], ago[0]) if days < 40000 else None
    if (day := re.search(r"\blast (" + "|".join(_DAYS) + r")\b", low)):
        back = (today.weekday() - _DAYS.index(day[1]) - 1) % 7 + 1
        return Period(today - timedelta(days=back), today - timedelta(days=back), f"last {day[1].title()}")
    if (named := _MONTH.search(low)):
        month = _MONTHS.index(named[1]) + 1
        year = int(named[2]) if named[2] else today.year - (month > today.month)
        return _month(year, month) if date(year, month, 1) <= today else None
    return None
