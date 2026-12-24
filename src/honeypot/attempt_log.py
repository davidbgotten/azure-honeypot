"""Writes login attempts to one file per day, one JSON object per line (JSONL)."""

import json
import logging
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# Everything below comes from an attacker, so we decide how much of it to keep.
MAX_FIELD_LENGTH = 256


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class LoginAttempt:
    timestamp: str
    source_ip: str
    username: str
    password: str
    client_version: str


class AttemptLog:
    def __init__(
        self,
        directory: Path,
        max_bytes_per_day: int,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._directory = directory
        self._max_bytes_per_day = max_bytes_per_day
        self._clock = clock  # replaced in tests, so they can control the date
        self._full_day: date | None = None
        directory.mkdir(parents=True, exist_ok=True)

    def record(self, source_ip: str, username: str, password: str, client_version: str) -> None:
        now = self._clock()
        attempt = LoginAttempt(
            timestamp=now.isoformat(timespec="milliseconds"),
            source_ip=source_ip,
            username=username[:MAX_FIELD_LENGTH],
            password=password[:MAX_FIELD_LENGTH],
            client_version=client_version[:MAX_FIELD_LENGTH],
        )
        # json.dumps escapes line breaks and control characters, so an attacker
        # cannot forge an extra log line by putting a newline in the username.
        line = json.dumps(asdict(attempt)) + "\n"

        path = self._directory / f"attempts-{now.date().isoformat()}.jsonl"
        size = path.stat().st_size if path.exists() else 0
        if size + len(line) > self._max_bytes_per_day:
            if self._full_day != now.date():
                logger.warning("Daily log limit reached, dropping attempts until UTC midnight")
                self._full_day = now.date()
            return
        with path.open("a", encoding="utf-8") as file:
            file.write(line)
