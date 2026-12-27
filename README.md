# azure-honeypot

A fake SSH server that records login attempts and never lets anyone in. It runs
in an isolated Azure environment. A public page with aggregated statistics is planned.

**Status:** the honeypot runs in Azure, and the attempts are stored outside the server. The
statistics page is built, but not published yet. The [project log](docs/project-log.md) describes the
steps, decisions and problems so far.

## Run it locally

Requires Docker.

```
docker compose up --build --detach
ssh -p 2222 root@localhost
```

Type any password; it is always rejected. See what was recorded:

```
docker compose exec honeypot sh -c "cat /data/logs/*.jsonl"
```

Stop it with `docker compose down`. Add `--volumes` to also delete the recorded data.

## Run the tests

```
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

## Azure

Defined in Terraform, in separate parts, so that the budget and the collected data stay when the
server is deleted:

1. [Monthly budget with email alerts](terraform/budget/README.md)
2. [Honeypot server and network](terraform/server/README.md)
3. [Storage for collected attempts](terraform/storage/README.md), and how to fetch them

## Statistics page

One HTML file with totals, built from the collected attempts. See it with made-up data, no installation
needed:

```
python website/build.py --demo
```

More in [website/README.md](website/README.md), also about how the page is published.

## Safety

- There is no shell, file transfer or port forwarding, so it cannot be used to reach others.
- The container runs without root, privileges or a writable file system, except for `/data`.
- Locally it only listens on `127.0.0.1`.
- Logs contain IP addresses, which can be personal data. They are never committed, and the addresses
  are removed before anything is stored outside the server.

Known limitation: passwords with emoji or invalid UTF-8 are rejected but not recorded.
