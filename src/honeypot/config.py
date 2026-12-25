"""Settings, read from environment variables so the same image runs anywhere."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    host: str = "127.0.0.1"  # only this computer; the Dockerfile overrides it
    port: int = 2222
    data_dir: Path = Path("data")
    # What we claim to be. Clients see "SSH-2.0-" followed by this text.
    server_version: str = "OpenSSH_9.6p1"
    # Same as OpenSSH's default. With 30 seconds, people typing by hand were cut off.
    login_timeout_seconds: int = 120
    max_attempts_per_connection: int = 6
    max_pending_connections: int = 100
    max_pending_per_ip: int = 10
    # Stops a flood of attempts from filling the disk.
    max_log_bytes_per_day: int = 50_000_000

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "Config":
        return cls(
            host=env.get("HONEYPOT_HOST", cls.host),
            port=int(env.get("HONEYPOT_PORT", cls.port)),
            data_dir=Path(env.get("HONEYPOT_DATA_DIR", cls.data_dir)),
        )
