"""Made-up attempts, so the page can be built and tested without real data."""

import random
from datetime import UTC, datetime, timedelta

FIRST_DAY = datetime(2027, 1, 1, tzinfo=UTC)
DAYS = 14

# Each value is followed by how often it is picked, compared with the others
COUNTRIES = {
    "US": 20, "CN": 18, "NL": 12, "DE": 11, "SG": 9, "IN": 8, "BR": 7, "VN": 6, "KR": 5,
    "FR": 4, "ID": 3, "GB": 3, "CA": 2, None: 2,
}  # fmt: skip
USERNAMES = {
    "root": 60, "admin": 20, "ubuntu": 12, "user": 10, "test": 9, "oracle": 7, "postgres": 7,
    "git": 5, "pi": 5, "debian": 4, "guest": 4, "hadoop": 3,
}  # fmt: skip
PASSWORDS = {
    "123456": 40, "password": 22, "admin": 18, "root": 14, "12345678": 12, "1234": 11,
    "P@ssw0rd": 9, "qwerty": 8, "test": 7, "123123": 6, "ubuntu": 5, "changeme": 4, "": 3,
}  # fmt: skip


def demo_attempts() -> list[dict]:
    """The same attempts every time, because the random numbers start from a fixed seed."""
    rng = random.Random(7)  # noqa: S311 - not used for security

    def pick(choices: dict):
        return rng.choices(list(choices), weights=list(choices.values()))[0]

    attempts = []
    for day in range(DAYS):
        for source in range(1, rng.randint(12, 30)):
            country = pick(COUNTRIES)
            time = FIRST_DAY + timedelta(days=day, minutes=rng.randrange(24 * 60))
            # Most give up quickly, a few try many passwords
            for _ in range(rng.choice([1, 2, 3, 5, 8, 30])):
                attempts.append(
                    {
                        "timestamp": time.isoformat(timespec="milliseconds"),
                        "source": source,
                        "country": country,
                        "username": pick(USERNAMES),
                        "password": pick(PASSWORDS),
                        "client_version": "SSH-2.0-Go",
                    }
                )
                time = min(
                    time + timedelta(seconds=rng.randint(2, 400)),
                    FIRST_DAY + timedelta(days=day, hours=23, minutes=59),
                )
    return attempts
