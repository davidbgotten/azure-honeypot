"""Tests for top_values() in website/stats.py.

pytest skips this file on its own, because the name does not start with test_. Run it with:

    pytest tests/exercise_top_values.py

When everything passes, rename it to test_top_values.py, so that GitHub Actions runs it too.
"""

from stats import TOP, Row, top_values


def passwords(*values):
    return [{"password": value, "username": "root"} for value in values]


def test_1_counts_each_value():
    attempts = passwords("123456", "123456", "123456")
    assert top_values(attempts, "password", {"123456"}) == [Row("123456", 3)]


def test_2_uses_the_field_it_is_asked_for():
    attempts = passwords("123456", "qwerty")
    assert top_values(attempts, "username", {"root"}) == [Row("root", 2)]


def test_3_skips_values_that_must_not_be_published():
    attempts = passwords("secret", "secret", "123456")
    assert top_values(attempts, "password", {"123456"}) == [Row("123456", 1)]


def test_4_most_tried_comes_first():
    attempts = passwords("a", "b", "b", "b", "c", "c")
    assert top_values(attempts, "password", {"a", "b", "c"}) == [
        Row("b", 3),
        Row("c", 2),
        Row("a", 1),
    ]


def test_5_same_count_is_sorted_alphabetically():
    attempts = passwords("c", "a", "b")
    assert top_values(attempts, "password", {"a", "b", "c"}) == [
        Row("a", 1),
        Row("b", 1),
        Row("c", 1),
    ]


def test_6_returns_at_most_ten():
    values = [f"password{n:02}" for n in range(TOP + 5)]
    rows = top_values(passwords(*values), "password", set(values))
    assert [row.label for row in rows] == values[:TOP]


def test_7_no_attempts_gives_an_empty_list():
    assert top_values([], "password", set()) == []
