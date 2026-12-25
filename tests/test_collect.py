import gzip
import json
import urllib.error
from datetime import date

import collect
import pytest

DAY = "2027-01-15"


def attempt(ip="203.0.113.7", time="10:00:00", **changes):
    return {
        "timestamp": f"{DAY}T{time}.000+00:00",
        "source_ip": ip,
        "username": "root",
        "password": "123456",
        "client_version": "SSH-2.0-test",
    } | changes


def clean(*attempts):
    return collect.remove_addresses(list(attempts), lambda ip: "NO")


def test_addresses_are_replaced_by_country_and_daily_number():
    result = clean(attempt("203.0.113.7"), attempt("198.51.100.9"), attempt("203.0.113.7"))
    assert [a["source"] for a in result] == [1, 2, 1]
    assert result[0] == {
        "timestamp": f"{DAY}T10:00:00.000+00:00",
        "source": 1,
        "country": "NO",
        "username": "root",
        "password": "123456",
        "client_version": "SSH-2.0-test",
    }
    assert "203.0.113.7" not in json.dumps(result)


def test_country_lookup():
    lookup = collect.CountryLookup(
        [
            ["198.51.100.0", "198.51.100.255", "SE"],
            ["192.0.2.0", "192.0.2.127", "NO"],
            ["203.0.113.0", "203.0.113.255", "ZZ"],
            ["2001:db8::", "2001:db8::ffff", "DK"],
        ]
    )
    assert lookup.country("192.0.2.0") == "NO"
    assert lookup.country("192.0.2.127") == "NO"
    assert lookup.country("192.0.2.128") is None  # between two ranges
    assert lookup.country("198.51.100.255") == "SE"
    assert lookup.country("1.1.1.1") is None  # before the first range
    assert lookup.country("203.0.113.7") is None  # marked as unknown
    assert lookup.country("unknown") is None


def test_log_is_grouped_by_day_and_unreadable_lines_are_counted():
    next_day = attempt(timestamp="2027-01-16T00:00:01.000+00:00")
    raw = f'{json.dumps(next_day)}\n{json.dumps(attempt())}\n{{"timestamp": "2027-\n'
    days, unreadable = collect.parse_log(raw)
    assert days == {DAY: [attempt()], "2027-01-16": [next_day]}
    assert unreadable == 1


def test_a_day_can_grow(tmp_path):
    first, second = attempt(), attempt(time="11:00:00")
    assert collect.save_day(tmp_path, DAY, clean(first))
    assert collect.save_day(tmp_path, DAY, clean(first, second))
    assert collect.read_day(tmp_path / f"attempts-{DAY}.jsonl") == clean(first, second)
    assert len(list(tmp_path.iterdir())) == 1


def test_saved_attempts_are_kept_if_the_server_was_replaced(tmp_path):
    collect.save_day(tmp_path, DAY, clean(attempt()))
    assert not collect.save_day(tmp_path, DAY, clean(attempt(time="12:00:00")))
    assert not collect.save_day(tmp_path, DAY, [])
    assert collect.read_day(tmp_path / f"attempts-{DAY}.jsonl") == clean(attempt())


def test_continues_from_the_newest_saved_day(tmp_path):
    assert collect.newest_saved_day(tmp_path / "missing") == "1970-01-01"
    for day in ("2027-01-15", "2027-01-14"):
        collect.save_day(tmp_path, day, clean(attempt()))
    assert collect.newest_saved_day(tmp_path) == "2027-01-15"


def test_uses_last_months_country_file_until_the_new_one_is_out(tmp_path, monkeypatch):
    def download(url):
        if "2027-01" in url:
            raise urllib.error.URLError("not found")
        return gzip.compress(b"192.0.2.0,192.0.2.255,NO\n")

    monkeypatch.setattr(collect, "download", download)
    path = tmp_path / "countries.csv.gz"
    collect.update_country_file(path, date(2027, 1, 1))
    assert collect.CountryLookup.from_file(path).country("192.0.2.1") == "NO"


def test_explains_a_missing_program(monkeypatch):
    monkeypatch.setattr(collect.shutil, "which", lambda name: None)
    with pytest.raises(collect.CollectError, match="az"):
        collect.run_program("az")
