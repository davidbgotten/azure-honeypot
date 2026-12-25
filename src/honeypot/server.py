"""The fake SSH server."""

import logging
from pathlib import Path

import asyncssh

from honeypot.attempt_log import AttemptLog
from honeypot.config import Config

logger = logging.getLogger(__name__)


class HoneypotServer(asyncssh.SSHServer):
    """Handles one connection. AsyncSSH creates a new instance per client.

    There is no code here for shells, commands, file transfer or port forwarding.
    AsyncSSH rejects all of those unless a server explicitly allows them, and they
    are only available after a successful login, which never happens.
    """

    def __init__(self, attempt_log: AttemptLog) -> None:
        self._attempt_log = attempt_log
        self._connection: asyncssh.SSHServerConnection | None = None

    def connection_made(self, conn: asyncssh.SSHServerConnection) -> None:
        self._connection = conn

    def begin_auth(self, username: str) -> bool:
        return True  # True means "authentication is required"

    def password_auth_supported(self) -> bool:
        return True

    def validate_password(self, username: str, password: str) -> bool:
        try:
            self._attempt_log.record(
                source_ip=self._connection_info("peername", ("unknown",))[0],
                username=username,
                password=password,
                client_version=self._connection_info("client_version", "unknown"),
            )
        except OSError:
            # For example a full disk. Log the problem, but still say no.
            logger.exception("Could not write login attempt")
        return False

    def _connection_info(self, name, default):
        if self._connection is None:
            return default
        return self._connection.get_extra_info(name) or default


def load_or_create_host_key(path: Path) -> asyncssh.SSHKey:
    """Keep the same key between restarts, like a real server would."""
    if path.exists():
        return asyncssh.read_private_key(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    key = asyncssh.generate_private_key("ssh-ed25519")
    path.touch(mode=0o600)
    key.write_private_key(path)
    return key


async def start_server(config: Config, attempt_log: AttemptLog) -> asyncssh.SSHAcceptor:
    host_key = load_or_create_host_key(config.data_dir / "keys" / "ssh_host_ed25519_key")
    return await asyncssh.listen(
        config.host,
        config.port,
        server_factory=lambda: HoneypotServer(attempt_log),
        server_host_keys=[host_key],
        server_version=config.server_version,
        login_timeout=config.login_timeout_seconds,
        max_auth_tries=config.max_attempts_per_connection,
        max_startups=config.max_pending_connections,
        per_source_max_startups=config.max_pending_per_ip,
        # Only passwords are interesting; do not even offer other login methods.
        public_key_auth=False,
        gss_host=None,
    )
