"""Builds the website from the collected attempts: python website/build.py

The result is one file in the data folder, which Git ignores. Nothing is published.
"""

import argparse
import json
import webbrowser
from pathlib import Path

import page
import stats
from demo import demo_attempts

REPO = Path(__file__).resolve().parent.parent
ATTEMPTS_DIR = REPO / "data" / "attempts"
OUTPUT_DIR = REPO / "data" / "website"
COUNTRY_NAMES = page.ASSETS / "countries.json"


def read_attempts(directory: Path) -> list[dict]:
    attempts = []
    for path in sorted(directory.glob("attempts-*.jsonl")):
        with path.open(encoding="utf-8") as file:
            attempts += [json.loads(line) for line in file]
    return attempts


def top_values(attempts: list[dict], field: str) -> list[stats.Row] | None:
    publishable = stats.publishable_values(attempts, field)
    rows = stats.top_values(attempts, field, publishable)
    # Check the result too, so that a mistake in the list cannot publish personal data
    if rows and not {row.label for row in rows} <= publishable:
        raise ValueError(f"The list of {field}s contains values that must not be published")
    return rows


def summarize(attempts: list[dict], demo: bool = False) -> page.Totals:
    attempts = stats.without_own_tests(attempts)
    names = json.loads(COUNTRY_NAMES.read_text(encoding="utf-8"))
    return page.Totals(
        attempts=len(attempts),
        days=stats.attempts_per_day(attempts),
        countries=stats.attempts_per_country(attempts, names),
        usernames=top_values(attempts, "username"),
        passwords=top_values(attempts, "password"),
        demo=demo,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the website with attack statistics.")
    parser.add_argument("--demo", action="store_true", help="use made-up attempts")
    parser.add_argument("--no-open", action="store_true", help="do not open the page in a browser")
    options = parser.parse_args()

    attempts = demo_attempts() if options.demo else read_attempts(ATTEMPTS_DIR)
    totals = summarize(attempts, options.demo)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / ("demo.html" if options.demo else "index.html")
    path.write_text(page.render(totals), encoding="utf-8", newline="\n")
    print(f"{totals.attempts} attempts. Saved {path}")
    if not options.no_open:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
