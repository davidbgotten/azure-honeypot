import re
from datetime import date

import build
import page
import pytest
import stats
from demo import demo_attempts

NAMES = {"NO": "Norway", "SE": "Sweden"}


def attempt(source=1, day="2027-01-15", hour=10, **changes):
    return {
        "timestamp": f"{day}T{hour:02}:00:00.000+00:00",
        "source": source,
        "country": "NO",
        "username": "root",
        "password": "123456",
        "client_version": "SSH-2.0-test",
    } | changes


def test_own_tests_are_left_out():
    mine = attempt(source=1, day="2026-12-25")
    attacks = [attempt(source=2, day="2026-12-25"), attempt(source=1, day="2026-12-26")]
    assert stats.without_own_tests([mine, *attacks]) == attacks


def test_days_without_attempts_are_included():
    days = stats.attempts_per_day(
        [attempt(day="2027-01-17", hour=23), attempt(hour=0), attempt(hour=0)]
    )
    assert [day.date for day in days] == [date(2027, 1, n) for n in (15, 16, 17)]
    assert [day.attempts for day in days] == [2, 0, 1]
    assert days[0].hours[0] == 2
    assert days[2].hours[23] == 1


def test_only_the_latest_days_are_shown():
    days = stats.attempts_per_day([attempt(day="2027-01-01"), attempt(day="2027-12-31")])
    assert len(days) == stats.MAX_DAYS
    assert days[-1].date == date(2027, 12, 31)


def test_countries_are_ranked_and_unknown_comes_last():
    countries = [None, None, None, "SE", "NO", "NO", "XX"]
    rows = stats.attempts_per_country([attempt(country=c) for c in countries], NAMES)
    assert rows == [
        stats.Row("Norway", 2),
        stats.Row("Sweden", 1),
        stats.Row("XX", 1),
        stats.Row("Unknown", 3),
    ]


def test_small_countries_are_added_together():
    codes = [f"A{n}" for n in range(stats.TOP)] * 2 + ["B1", "B2"]
    rows = stats.attempts_per_country([attempt(country=c) for c in codes], {})
    assert len(rows) == stats.TOP + 1
    assert rows[-1] == stats.Row("Other countries", 2)


def test_a_value_needs_several_sources_on_the_same_day():
    shared = [attempt(source=n, password="shared") for n in (1, 2, 3)]
    stubborn = [attempt(source=1, password="stubborn")] * 50
    # Source 1 on three days can be the same attacker
    returning = [attempt(day=f"2027-01-{n}", password="returning") for n in (15, 16, 17)]
    values = stats.publishable_values(shared + stubborn + returning, "password")
    assert values == {"shared"}


@pytest.mark.parametrize(
    "value", ["ola@example.com", "203.0.113.7", "root@203.0.113.7", "vm-203-0-113-7"]
)
def test_personal_data_is_never_publishable(value):
    attempts = [attempt(source=n, username=value) for n in range(1, 20)]
    assert stats.publishable_values(attempts, "username") == set()


def test_common_passwords_are_not_mistaken_for_personal_data():
    for password in ("P@ssw0rd", "12345678", "1q2w3e4r"):
        attempts = [attempt(source=n, password=password) for n in (1, 2, 3)]
        assert stats.publishable_values(attempts, "password") == {password}


def test_the_build_stops_if_a_list_contains_something_private(monkeypatch):
    monkeypatch.setattr(stats, "top_values", lambda *_: [stats.Row("private", 1)])
    with pytest.raises(ValueError, match="must not be published"):
        build.summarize([attempt()])


def test_text_from_attackers_cannot_become_html():
    evil = '<script>alert("x")</script>'
    rows = page.ranking([stats.Row(evil, 1)], "")
    assert "<script" not in rows
    assert "&lt;script&gt;" in rows
    assert page.text("a\u202eb\x00") == "a\ufffdb\ufffd"
    assert page.text("") == "(empty)"
    assert len(page.text("a" * 256)) == page.MAX_LABEL


def test_heading_names_a_country_only_when_it_is_alone_at_the_top():
    norway, sweden = stats.Row("Norway", 2), stats.Row("Sweden", 1)
    assert page.country_heading([norway, sweden]) == "Top of the list: Norway"
    for rows in ([], [norway], [norway, stats.Row("Sweden", 2)], [norway, stats.Row("Unknown", 9)]):
        assert page.country_heading(rows) == "Where the attempts come from"


def test_only_the_pages_own_script_may_run():
    html = page.render(build.summarize([attempt()]))
    script = re.search(r"<script>(.*?)</script>", html, re.DOTALL)[1]
    assert f"script-src '{page.digest(script)}'" in html


def test_page_with_demo_data():
    attempts = demo_attempts()
    html = page.render(build.summarize(attempts, demo=True))
    assert f"{len(attempts):,} login attempts" in html
    assert "made up" in html
    assert "https://db-ip.com" in html


@pytest.mark.parametrize("rows", [None, []])
def test_page_works_without_attempts_or_finished_lists(monkeypatch, rows):
    monkeypatch.setattr(stats, "top_values", lambda *_: rows)
    html = page.render(build.summarize([]))
    assert "0 login attempts" in html
    assert "made up" not in html
