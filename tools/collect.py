"""Fetches login attempts from the server, removes the IP addresses and stores the rest.

Runs on your own computer: python tools/collect.py
Uses only the standard library, plus the programs ssh, terraform and az.
"""

import argparse
import bisect
import csv
import gzip
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import date, timedelta
from ipaddress import IPv4Address
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA_DIR = REPO / "data"  # ignored by Git
ATTEMPTS_DIR = DATA_DIR / "attempts"
COUNTRY_FILE = DATA_DIR / "dbip-country-lite.csv.gz"
SSH_KEY = Path.home() / ".ssh" / "azure-honeypot"

ADMIN_PORT = "50022"
ADMIN_USER = "vmadmin"
SERVER_LOG_DIR = "/var/lib/docker/volumes/honeypot_honeypot-data/_data/logs"

COUNTRY_URL = "https://download.db-ip.com/free/dbip-country-lite-{month}.csv.gz"
COUNTRY_MAX_AGE_DAYS = 31


class CollectError(Exception):
    """A problem to explain to the user without a stack trace."""


class CountryLookup:
    """Finds the country of an IPv4 address, without sending the address to anyone.

    The database is a list of address ranges. bisect finds the last range that starts at or before
    the address, like TreeMap.floorEntry in Java.
    """

    def __init__(self, rows: Iterable[list[str]]) -> None:
        # The file also has IPv6 ranges, but the server only has an IPv4 address
        ranges = sorted(
            (int(IPv4Address(start)), int(IPv4Address(end)), country)
            for start, end, country in rows
            if ":" not in start
        )
        self._starts = [start for start, _, _ in ranges]
        self._ranges = ranges

    @classmethod
    def from_file(cls, path: Path) -> "CountryLookup":
        with gzip.open(path, "rt", encoding="utf-8", newline="") as file:
            return cls(csv.reader(file))

    def country(self, ip: str) -> str | None:
        try:
            address = int(IPv4Address(ip))
        except ValueError:
            return None
        index = bisect.bisect_right(self._starts, address) - 1
        if index < 0:
            return None
        _, end, country = self._ranges[index]
        # ZZ is the database's code for unknown, for example private addresses
        return country if address <= end and country != "ZZ" else None


def parse_log(raw: str) -> tuple[dict[str, list[dict]], int]:
    """Group the server's log lines by day. Also returns how many lines were unreadable."""
    days: dict[str, list[dict]] = defaultdict(list)
    unreadable = 0
    # Not splitlines(), which also splits on characters that are allowed inside JSON text
    for line in raw.split("\n"):
        if not line:
            continue
        try:
            attempt = json.loads(line)
        except json.JSONDecodeError:
            unreadable += 1  # for example cut off because the disk was full
            continue
        days[attempt["timestamp"][:10]].append(attempt)
    return days, unreadable


def remove_addresses(attempts: list[dict], find_country: Callable[[str], str | None]) -> list[dict]:
    """Replace each IP address with its country and a number that only means something that day.

    The first address of the day becomes 1, the next new one 2, and so on. The number cannot be
    turned back into an address, and the same attacker gets another number the next day.
    """
    numbers: dict[str, int] = {}
    result = []
    for attempt in attempts:
        ip = attempt["source_ip"]
        result.append(
            {
                "timestamp": attempt["timestamp"],
                "source": numbers.setdefault(ip, len(numbers) + 1),
                "country": find_country(ip),
                "username": attempt["username"],
                "password": attempt["password"],
                "client_version": attempt["client_version"],
            }
        )
    return result


def read_day(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def save_day(directory: Path, day: str, attempts: list[dict]) -> bool:
    """Write one day. Returns False, and changes nothing, if attempts would be lost.

    A day normally only grows. If what we already have is not the beginning of what we got now,
    the server was replaced that day and its log started again.
    """
    path = directory / f"attempts-{day}.jsonl"
    if path.exists():
        saved = [attempt["timestamp"] for attempt in read_day(path)]
        if saved != [attempt["timestamp"] for attempt in attempts[: len(saved)]]:
            return False

    directory.mkdir(parents=True, exist_ok=True)
    # Write to another file first, so that an interruption cannot leave half a day behind
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as file:
        for attempt in attempts:
            file.write(json.dumps(attempt) + "\n")
    temporary.replace(path)
    return True


def newest_saved_day(directory: Path) -> str:
    """The day to continue from. It may have grown since the last time, so fetch it again."""
    names = sorted(path.stem for path in directory.glob("attempts-*.jsonl"))
    return names[-1].removeprefix("attempts-") if names else "1970-01-01"


def run_program(name: str, *arguments: str) -> str:
    """Run a program and return what it printed. Its error messages go straight to the screen."""
    # which() finds the full path. Windows needs it for az, which is really az.cmd.
    program = shutil.which(name)
    if program is None:
        raise CollectError(f"Could not find the program {name}. Is it installed?")
    # Arguments are passed as a list, not through a shell. Attackers' data is never among them.
    result = subprocess.run(  # noqa: S603
        [program, *arguments], stdout=subprocess.PIPE, encoding="utf-8", check=False
    )
    if result.returncode != 0:
        raise CollectError(f"{name} failed, see the message above.")
    return result.stdout


def terraform_output(folder: str, name: str) -> str:
    return run_program("terraform", f"-chdir={REPO / 'terraform' / folder}", "output", "-raw", name)


def fetch_log(host: str, since: str) -> str:
    """Read the log files changed on or after a day. Nothing is changed on the server."""
    # The logs belong to the honeypot's user, so reading them requires sudo
    command = (
        f"sudo find {SERVER_LOG_DIR} -name 'attempts-*.jsonl' -newermt '{since}' -exec cat {{}} +"
    )
    try:
        return run_program(
            "ssh", "-C", "-i", str(SSH_KEY), "-p", ADMIN_PORT,
            "-o", "ConnectTimeout=15", f"{ADMIN_USER}@{host}", command,
        )  # fmt: skip
    except CollectError as error:
        raise CollectError(
            f"{error} If it timed out, your IP address may have changed: "
            "see terraform/server/README.md."
        ) from None


def download(url: str) -> bytes:
    # A fixed https address, so this cannot be tricked into opening a local file
    request = urllib.request.Request(url, headers={"User-Agent": "python-collector"})  # noqa: S310
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
        return response.read()


def update_country_file(path: Path, today: date) -> None:
    """Download the country database (IP Geolocation by DB-IP) if ours is missing or old."""
    if path.exists() and time.time() - path.stat().st_mtime < COUNTRY_MAX_AGE_DAYS * 86400:
        return
    # A new file comes every month. On the first day, it may not be there yet.
    last_month = today.replace(day=1) - timedelta(days=1)
    for month in (today, last_month):
        try:
            content = download(COUNTRY_URL.format(month=f"{month:%Y-%m}"))
        except (urllib.error.URLError, TimeoutError):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return
    if not path.exists():
        raise CollectError("Could not download the country database from db-ip.com. Try again.")
    print("Could not update the country database, using the old one.")


def upload(directory: Path) -> None:
    """Copy all days to Azure Storage, signed in as you. Also repairs earlier failed uploads."""
    run_program(
        "az", "storage", "blob", "upload-batch",
        "--account-name", terraform_output("storage", "storage_account"),
        "--destination", terraform_output("storage", "container"),
        "--source", str(directory),
        "--pattern", "*.jsonl",
        "--auth-mode", "login",
        "--overwrite",
        "--only-show-errors",
        "--output", "none",
    )  # fmt: skip


def collect() -> None:
    update_country_file(COUNTRY_FILE, date.today())
    countries = CountryLookup.from_file(COUNTRY_FILE)

    raw = fetch_log(terraform_output("server", "public_ip"), newest_saved_day(ATTEMPTS_DIR))
    days, unreadable = parse_log(raw)
    if unreadable:
        print(f"Skipped {unreadable} unreadable lines.")
    if not days:
        print("No new attempts.")

    for day, attempts in sorted(days.items()):
        cleaned = remove_addresses(attempts, countries.country)
        if save_day(ATTEMPTS_DIR, day, cleaned):
            sources = len({attempt["source"] for attempt in cleaned})
            print(f"{day}: {len(cleaned)} attempts from {sources} addresses")
        else:
            print(f"{day}: NOT SAVED. The server's log started again, so the first copy was kept.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch login attempts from the honeypot.")
    parser.add_argument(
        "--local-only", action="store_true", help="save on this computer, but do not upload"
    )
    options = parser.parse_args()
    try:
        collect()
        print(f"Saved in {ATTEMPTS_DIR}")
        if not options.local_only:
            upload(ATTEMPTS_DIR)
            print("Uploaded to Azure Storage")
    except CollectError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
