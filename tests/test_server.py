"""Starts the real server on a free port and connects with a real SSH client."""

import asyncio
import json

import asyncssh
import pytest
import pytest_asyncio

from honeypot.attempt_log import AttemptLog
from honeypot.config import Config
from honeypot.server import HoneypotServer, load_or_create_host_key, start_server


@pytest_asyncio.fixture
async def honeypot(tmp_path):
    config = Config(host="127.0.0.1", port=0, data_dir=tmp_path)
    log = AttemptLog(tmp_path / "logs", config.max_log_bytes_per_day)
    server = await start_server(config, log)
    yield server.get_port()
    server.close()
    await server.wait_closed()


def attempts(tmp_path):
    return [
        json.loads(line)
        for path in (tmp_path / "logs").iterdir()
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


async def try_login(port, username="root", password="123456", **options):
    async with asyncssh.connect(
        "127.0.0.1",
        port,
        username=username,
        password=password,
        known_hosts=None,
        client_keys=None,
        config=None,
        **options,
    ):
        pytest.fail("The honeypot must never accept a login")


@pytest.mark.parametrize("method", ["password", "keyboard-interactive"])
async def test_login_is_rejected_and_recorded(honeypot, tmp_path, method):
    with pytest.raises(asyncssh.PermissionDenied):
        await try_login(honeypot, "admin", "hunter2", preferred_auth=method)

    recorded = attempts(tmp_path)
    assert len(recorded) == 1
    assert recorded[0]["source_ip"] == "127.0.0.1"
    assert recorded[0]["username"] == "admin"
    assert recorded[0]["password"] == "hunter2"
    assert recorded[0]["client_version"].startswith("SSH-2.0-AsyncSSH")


@pytest.mark.parametrize("username, password", [("root", ""), ("", "root"), ("bruker", "påske")])
async def test_unusual_credentials_are_rejected(honeypot, tmp_path, username, password):
    with pytest.raises(asyncssh.PermissionDenied):
        await try_login(honeypot, username, password, preferred_auth="password")
    assert attempts(tmp_path)[0]["password"] == password


async def test_password_asyncssh_cannot_decode_ends_the_connection(honeypot, tmp_path):
    """Known limitation: AsyncSSH drops emoji and invalid UTF-8 before we see them."""
    with pytest.raises(asyncssh.ProtocolError):
        await try_login(honeypot, password="🐣", preferred_auth="password")
    assert attempts(tmp_path) == []

    with pytest.raises(asyncssh.PermissionDenied):
        await try_login(honeypot)
    assert len(attempts(tmp_path)) == 1


async def test_connection_is_closed_after_too_many_attempts(honeypot, tmp_path):
    class GuessingClient(asyncssh.SSHClient):
        guesses = 0

        def password_auth_requested(self):
            self.guesses += 1
            return f"guess{self.guesses}" if self.guesses <= 50 else None

    with pytest.raises(asyncssh.DisconnectError):
        await asyncssh.connect(
            "127.0.0.1",
            honeypot,
            username="root",
            client_factory=GuessingClient,
            known_hosts=None,
            client_keys=None,
            config=None,
            preferred_auth="password",
        )
    assert len(attempts(tmp_path)) == Config().max_attempts_per_connection


async def test_banner_looks_like_openssh(honeypot):
    reader, writer = await asyncio.open_connection("127.0.0.1", honeypot)
    assert (await reader.readline()).startswith(b"SSH-2.0-OpenSSH_9.6p1")
    writer.close()
    await writer.wait_closed()


async def test_idle_connection_is_closed_after_login_timeout(tmp_path):
    config = Config(host="127.0.0.1", port=0, data_dir=tmp_path, login_timeout_seconds=1)
    server = await start_server(config, AttemptLog(tmp_path / "logs", 1000))
    reader, writer = await asyncio.open_connection("127.0.0.1", server.get_port())
    await asyncio.wait_for(reader.read(), timeout=5)  # returns when the server hangs up
    writer.close()
    server.close()
    await server.wait_closed()


async def test_survives_garbage_input(honeypot, tmp_path):
    _, writer = await asyncio.open_connection("127.0.0.1", honeypot)
    writer.write(b"GET / HTTP/1.1\r\n\r\n" + bytes(range(256)))
    await writer.drain()
    writer.close()

    with pytest.raises(asyncssh.PermissionDenied):
        await try_login(honeypot)
    assert len(attempts(tmp_path)) == 1


def test_login_is_rejected_even_if_logging_fails():
    class BrokenLog:
        def record(self, **_):
            raise OSError("disk full")

    assert HoneypotServer(BrokenLog()).validate_password("root", "root") is False


def test_shell_and_forwarding_stay_disabled():
    """Second line of defence: guards against someone enabling these later."""
    server = HoneypotServer(attempt_log=None)
    assert server.session_requested() is False
    assert server.connection_requested("example.com", 80, "127.0.0.1", 1234) is False
    assert server.server_requested("", 8080) is False
    assert server.unix_connection_requested("/var/run/docker.sock") is False
    assert server.unix_server_requested("/tmp/x.sock") is False


def test_host_key_is_kept_between_restarts(tmp_path):
    path = tmp_path / "keys" / "host_key"
    first = load_or_create_host_key(path)
    second = load_or_create_host_key(path)
    assert first.get_fingerprint() == second.get_fingerprint()
