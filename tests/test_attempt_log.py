import json
from datetime import UTC, datetime

from honeypot.attempt_log import MAX_FIELD_LENGTH, AttemptLog


def make_log(directory, now="2027-01-15T23:59:00", max_bytes=100_000):
    current = {"now": datetime.fromisoformat(now).replace(tzinfo=UTC)}
    return AttemptLog(directory, max_bytes, clock=lambda: current["now"]), current


def record(log, username="root", password="123456"):
    log.record("203.0.113.7", username, password, "SSH-2.0-test")


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_records_all_fields(tmp_path):
    log, _ = make_log(tmp_path)
    record(log)
    assert read(tmp_path / "attempts-2027-01-15.jsonl") == [
        {
            "timestamp": "2027-01-15T23:59:00.000+00:00",
            "source_ip": "203.0.113.7",
            "username": "root",
            "password": "123456",
            "client_version": "SSH-2.0-test",
        }
    ]


def test_starts_a_new_file_each_day(tmp_path):
    log, clock = make_log(tmp_path)
    record(log)
    clock["now"] = datetime(2027, 1, 16, 0, 1, tzinfo=UTC)
    record(log)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "attempts-2027-01-15.jsonl",
        "attempts-2027-01-16.jsonl",
    ]


def test_newline_in_username_cannot_forge_a_log_line(tmp_path):
    log, _ = make_log(tmp_path)
    record(log, username='root"}\n{"username": "forged')
    attempts = read(tmp_path / "attempts-2027-01-15.jsonl")
    assert len(attempts) == 1
    assert attempts[0]["username"] == 'root"}\n{"username": "forged'


def test_long_values_are_cut(tmp_path):
    log, _ = make_log(tmp_path)
    record(log, username="u" * 1000, password="p" * 1000)
    attempt = read(tmp_path / "attempts-2027-01-15.jsonl")[0]
    assert len(attempt["username"]) == MAX_FIELD_LENGTH
    assert len(attempt["password"]) == MAX_FIELD_LENGTH


def test_stops_writing_at_daily_limit_and_resumes_next_day(tmp_path):
    log, clock = make_log(tmp_path, max_bytes=500)
    for _ in range(50):
        record(log)
    assert 0 < (tmp_path / "attempts-2027-01-15.jsonl").stat().st_size <= 500

    clock["now"] = datetime(2027, 1, 16, 0, 1, tzinfo=UTC)
    record(log)
    assert len(read(tmp_path / "attempts-2027-01-16.jsonl")) == 1
