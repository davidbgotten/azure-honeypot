"""Turns the totals into one HTML file.

User names and passwords are written by attackers. Everything that is put into the page goes through
text(), so that a password like <script> is shown as text and not run by the browser.
"""

import base64
import hashlib
import html
import math
from dataclasses import dataclass
from pathlib import Path
from string import Template

from stats import MIN_SOURCES, Day, Row

ASSETS = Path(__file__).resolve().parent / "assets"
MAX_LABEL = 28


@dataclass(frozen=True)
class Totals:
    attempts: int
    days: list[Day]
    countries: list[Row]
    usernames: list[Row] | None
    passwords: list[Row] | None
    demo: bool


def text(value: str) -> str:
    """Make a value safe to put anywhere in the page, also inside an attribute."""
    if value == "":
        return "(empty)"
    # Invisible characters could, for example, reverse the direction of the text after them
    visible = "".join(c if c.isprintable() else "\N{REPLACEMENT CHARACTER}" for c in value)
    if len(visible) > MAX_LABEL:
        visible = visible[: MAX_LABEL - 1] + "…"
    return html.escape(visible)


def plural(count: int, word: str) -> str:
    return f"{count:,} {word}" if count == 1 else f"{count:,} {word}s"


def day_name(day: Day) -> str:
    return f"{day.date.day} {day.date:%b}"


def hour_rows(days: list[Day]) -> str:
    """One line per day with 24 keyholes. The area of a keyhole shows the number of attempts."""
    busiest = max((max(day.hours) for day in days), default=0)
    lines = []
    for day in days:
        keyholes = []
        for hour, count in enumerate(day.hours):
            if count:
                place = f"translate({hour * 20 + 10} 14) scale({math.sqrt(count / busiest):.2f})"
                mark = f'<use href="#keyhole" transform="{place}"/>'
            else:
                mark = f'<circle cx="{hour * 20 + 10}" cy="14" r="1"/>'
            tip = f"{day_name(day)}, {hour:02}:00 to {hour:02}:59: {plural(count, 'attempt')}"
            peak = ' class="peak"' if count and count == busiest else ""
            keyholes.append(
                f'<g{peak} data-tip="{tip}">'
                f'<rect x="{hour * 20}" width="20" height="28"/>{mark}</g>'
            )
        lines.append(
            f'<tr><th scope="row">{day_name(day)}</th>'
            f'<td><svg viewBox="0 0 480 28" aria-hidden="true">{"".join(keyholes)}</svg></td>'
            f"<td>{day.attempts:,}</td></tr>"
        )
    return "\n".join(lines)


def ranking(rows: list[Row] | None, empty: str) -> str:
    if rows is None:
        return '<p class="empty">This list is not ready yet.</p>'
    if not rows:
        return f'<p class="empty">{empty}</p>'
    most = max(row.attempts for row in rows)
    lines = "\n".join(
        f'<tr><th scope="row"><bdi>{text(row.label)}</bdi></th>'
        f'<td><i style="width:{100 * row.attempts / most:.1f}%"></i></td>'
        f"<td>{row.attempts:,}</td></tr>"
        for row in rows
    )
    return f'<table class="ranking">{lines}</table>'


def period(days: list[Day]) -> str:
    if not days:
        return "No attacks have been collected yet."
    if len(days) == 1:
        return f"Collected on {day_name(days[0])} {days[0].date.year}."
    first, last = days[0], days[-1]
    return f"The table shows {day_name(first)} to {day_name(last)} {last.date.year}."


def country_heading(rows: list[Row]) -> str:
    counts = [row.attempts for row in rows]
    # Only name a country that is alone at the top. "Other countries" and "Unknown" are always last.
    if len(rows) < 2 or counts[0] <= max(counts[1:]):
        return "Where the attempts come from"
    return f"Top of the list: {text(rows[0].label)}"


def digest(content: str) -> str:
    """The fingerprint that allows exactly this script, and no other, to run on the page."""
    return "sha256-" + base64.b64encode(hashlib.sha256(content.encode()).digest()).decode()


def render(totals: Totals) -> str:
    script = (ASSETS / "page.js").read_text(encoding="utf-8")
    font = base64.b64encode((ASSETS / "martian-mono.woff2").read_bytes()).decode()
    not_enough = f"Nothing to show yet. A value needs {MIN_SOURCES} attackers on the same day."
    return Template((ASSETS / "page.html").read_text(encoding="utf-8")).substitute(
        style=(ASSETS / "page.css").read_text(encoding="utf-8").replace("FONT_DATA", font),
        script=script,
        script_digest=digest(script),
        demo='<p class="demo">Demo: all numbers on this page are made up.</p>'
        if totals.demo
        else "",
        headline=plural(totals.attempts, "login attempt"),
        period=period(totals.days),
        hour_rows=hour_rows(totals.days),
        usernames=ranking(totals.usernames, not_enough),
        passwords=ranking(totals.passwords, not_enough),
        country_heading=country_heading(totals.countries),
        countries=ranking(totals.countries, "Nothing to show yet."),
        min_sources=MIN_SOURCES,
    )
