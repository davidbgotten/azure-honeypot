"""Entry point: python -m honeypot"""

import asyncio
import logging
import signal

from honeypot.attempt_log import AttemptLog
from honeypot.config import Config
from honeypot.server import start_server


async def run() -> None:
    config = Config.from_env()
    attempt_log = AttemptLog(config.data_dir / "logs", config.max_log_bytes_per_day)
    server = await start_server(config, attempt_log)
    logging.info("Honeypot listening on port %d", config.port)

    stop = asyncio.Event()
    try:
        # "docker stop" sends SIGTERM. Windows does not support this handler,
        # but there Ctrl+C still works when running without Docker.
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, stop.set)
    except NotImplementedError:
        pass
    try:
        await stop.wait()
    finally:
        server.close()
        await server.wait_closed()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # AsyncSSH logs usernames and addresses at INFO. Those belong only in our own log.
    logging.getLogger("asyncssh").setLevel(logging.ERROR)
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
