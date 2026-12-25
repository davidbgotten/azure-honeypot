"""Turns login attempts into the totals shown on the website.

An attempt is one line written by tools/collect.py, read as a dict.
"""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

# My own tests, as (day, source). They are not attacks, so they are left out.
# The first attempts ever came from my own test, right after the honeypot was opened.
OWN_TESTS = {("2026-12-25", 1)}

# User names and passwords can contain personal data. A value is only published if at least this
# many different addresses tried it on the same day. Then it comes from a list that attackers share.
MIN_SOURCES = 3

TOP = 10
MAX_DAYS = 31

# Never published, however common they are. Attackers also try the address of the server itself.
EMAIL = re.compile(r"\S@\S+\.\w")
IP_ADDRESS = re.compile(r"\d{1,3}([._-]\d{1,3}){3}")


@dataclass(frozen=True)
class Row:
    """One line in a list, like a record in Java."""

    label: str
    attempts: int


@dataclass(frozen=True)
class Day:
    date: date
    hours: list[int]  # 24 numbers, attempts per hour in UTC

    @property
    def attempts(self) -> int:
        return sum(self.hours)


def without_own_tests(attempts: list[dict]) -> list[dict]:
    return [a for a in attempts if (a["timestamp"][:10], a["source"]) not in OWN_TESTS]


def attempts_per_day(attempts: list[dict]) -> list[Day]:
    """The latest days, oldest first. Days without attempts are included as zeros."""
    hours: dict[date, list[int]] = defaultdict(lambda: [0] * 24)
    for attempt in attempts:
        # The timestamp looks like 2027-01-15T10:00:00.000+00:00
        day, hour = attempt["timestamp"][:10], attempt["timestamp"][11:13]
        hours[date.fromisoformat(day)][int(hour)] += 1
    if not hours:
        return []
    first, last = min(hours), max(hours)
    first = max(first, last - timedelta(days=MAX_DAYS - 1))
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    return [Day(day, hours[day]) for day in days]


def attempts_per_country(attempts: list[dict], names: dict[str, str]) -> list[Row]:
    """The countries with the most attempts. The rest are added together as one row."""
    codes = Counter(attempt["country"] for attempt in attempts)
    unknown = codes.pop(None, 0)
    ranked = sorted(codes.items(), key=lambda item: (-item[1], item[0]))
    rows = [Row(names.get(code, code), count) for code, count in ranked[:TOP]]
    if others := sum(count for _, count in ranked[TOP:]):
        rows.append(Row("Other countries", others))
    if unknown:
        rows.append(Row("Unknown", unknown))
    return rows


def publishable_values(attempts: list[dict], field: str) -> set[str]:
    """The user names or passwords that can be shown without giving away personal data."""
    sources = defaultdict(set)
    for attempt in attempts:
        # The number of a source only means something within one day, so count each day separately
        sources[attempt[field], attempt["timestamp"][:10]].add(attempt["source"])
    return {
        value
        for (value, _), seen in sources.items()
        if len(seen) >= MIN_SOURCES and not EMAIL.search(value) and not IP_ADDRESS.search(value)
    }


def top_values(attempts: list[dict], field: str, publishable: set[str]) -> list[Row] | None:
    """The most tried values of a field, for the lists of user names and passwords.

    field is "username" or "password", so attempt[field] is the value that was typed.

    - Skip values that are not in publishable.
    - Count how many attempts each remaining value has.
    - Put the most tried first. Values with the same count are sorted alphabetically.
    - Return at most TOP rows.

    Check it with: pytest tests/exercise_top_values.py
    """
    counts = Counter()
    for attempt in attempts:
        value = attempt[field]
        if value in publishable:
            counts[value] += 1

    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))

    rows = []
    for value, count in ranked[:TOP]:
        rows.append(Row(value, count))
    return rows
