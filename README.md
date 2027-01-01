# Azure Honeypot

A fake SSH server in Azure that records login attempts from strangers and never lets anyone in. The
results are shown on a public page, without personal data.

**[See the live statistics](https://davidbgotten.github.io/azure-honeypot/)** ·
[Read the project log](docs/project-log.md)

[![The top of the statistics page: 22,414 login attempts, none got in. A table with one keyhole per hour, from 25 to 31 December, shows that they came in waves.](docs/images/statistics-page.png)](https://davidbgotten.github.io/azure-honeypot/)

## What the first six days showed

The honeypot opened on the evening of 25 December 2026. By the afternoon of 31 December, it had recorded
22,414 attempts:

- **They come in waves.** The 24 busiest of about 140 hours had 73% of the attempts. The busiest single
  hour had 1,288.
- **They guess the obvious.** `root` was the user name in 35% of the attempts. The most tried password
  was `123456`.
- **Most came from one country.** 61% came from addresses registered in France. That is not
  necessarily where the attackers are.

These numbers and the picture are from 31 December. The live page may be newer.

## How it works

```mermaid
flowchart LR
    attackers([Internet]) -- "port 22" --> honeypot
    subgraph azure [Azure]
        subgraph server [Server in its own network]
            honeypot[Honeypot container]
        end
        storage[(Private storage)]
    end
    subgraph computer [My computer]
        collect[collect.py] --> build[publish.py]
    end
    server -- "logs, over admin SSH" --> collect
    collect -- "without IP addresses" --> storage
    build -- "totals only" --> pages[GitHub Pages]
```

1. **Record:** a small Python server answers on the SSH port, writes down the user name and password,
   and says no.
2. **Collect:** a script on my computer fetches the logs, replaces each IP address with a country and a
   number that only means something that day, and saves a copy in Azure Storage.
3. **Publish:** another script counts the attempts and builds one HTML file. I look through it before
   it goes online.

| Part | Built with |
|---|---|
| Honeypot | Python, AsyncSSH, Docker |
| Infrastructure | Terraform, Azure (virtual machine, network, storage, budget) |
| Statistics page | Python standard library, HTML, CSS, JavaScript, GitHub Pages |
| Tests | pytest, `terraform test`, Ruff, GitHub Actions |

## Choices I made

| Choice | Why | What it costs |
|---|---|---|
| A small server of my own instead of a ready-made honeypot such as Cowrie | It has no shell, so there is less to misuse, and it is small enough to explain fully | It does not show what attackers do after logging in |
| My computer fetches the logs | The server has no access to the storage, so someone who breaks into it cannot reach the stored copies | I must run a script at least every other week |
| No IP addresses outside the server | They can be personal data, and the page only needs countries and totals | I cannot follow an attacker from one day to the next |
| A finished HTML file instead of a web app | Nothing to run, pay for or attack | The page is only as fresh as my last update |
| Terraform runs from my computer, not from GitHub | The repository is public, and GitHub has no access to my Azure account | No automatic deployment |

## Security

- **It is built so that it cannot attack others.** While the honeypot is open, the Azure firewall blocks
  new connections from the server to the internet. A second firewall on the server stops the container
  from starting connections.
- **There is nothing to log in to.** The honeypot has no shell, file transfer or port forwarding. Its
  container runs without root and can only write to its data folder.
- **Admin access is separate.** The real SSH server uses another port, accepts one IP address and
  requires a key.
- **Attackers' text is not trusted.** A password can be a piece of HTML, so the page escapes it and only
  runs its own script.
- **Personal data is limited.** The server deletes its logs after about 30 days. A user name or password
  is only published if at least three addresses tried it on the same day, and never if it contains an
  email or IP address.

## Cost

The project runs on Azure for Students, which gives 100 USD for a year. The estimate is about 6 USD per
month within the free server hours, and 14 without them. A budget with email alerts was the first thing
I created. It warns, but does not stop anything.

## Try it on your own computer

This needs Docker, but not Azure:

```
docker compose up --build --detach
ssh -p 2222 root@localhost
```

Type any password; it is always rejected. See what was recorded, then stop the honeypot and delete the
data:

```
docker compose exec honeypot sh -c "cat /data/logs/*.jsonl"
docker compose down --volumes
```

To see the statistics page with made-up data, you only need Python 3.11 or newer:

```
python website/build.py --demo
```

### Run the tests

```
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

GitHub Actions runs them on Linux and Windows for every pull request. It also starts the container and
tries to log in, and tests the Terraform code without signing in to Azure.

## Set it up in Azure

There are three Terraform folders, so the budget and the collected data stay when the server is deleted.
Each guide also explains how to delete that part.

1. [Monthly budget with email alerts](terraform/budget/README.md)
2. [Honeypot server and network](terraform/server/README.md), including how to open, close and stop it
3. [Storage for collected attempts](terraform/storage/README.md), and how to fetch them

Then [build and publish the statistics page](website/README.md).

## Known limitations

- Only password attempts are recorded. Passwords with emoji or invalid UTF-8 are rejected, but not
  recorded.
- The server must be closed to attackers while it downloads security updates, about once a month.
- Azure's own DNS and metadata addresses are not covered by ordinary firewall rules. The server can
  always reach them, but the container cannot.

## How it was made

I am a computer engineering student, and I built this to learn Azure, Terraform and security in
practice. The code and most of the documentation were written together with Claude, an AI assistant. I made
the decisions, ran Terraform, tested the honeypot and approved each change. With guidance, I also wrote
`top_values()`, the function behind the lists of user names and passwords.

The [project log](docs/project-log.md) shows the process, including what went wrong.

## Credits

Country data: [IP Geolocation by DB-IP](https://db-ip.com),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Font on the statistics page:
[Martian Mono](https://github.com/evilmartians/mono), [SIL Open Font License](website/assets/OFL.txt).
