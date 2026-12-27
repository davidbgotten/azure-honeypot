# Project log

What was done, what was decided and why, and which problems came up. It is updated after each step
and is source material for the [README](../README.md).

**Who did what:** the code and most of the documentation are written together with Claude, an AI
assistant. David made the decisions, tested the honeypot, ran Terraform, checked the server and
approved each change. He also wrote the function behind the lists of user names and passwords on the
website, with guidance from Claude.

| Step | Status |
|---|---|
| 1. Architecture and cost | Done 24 December 2026 |
| 2. Honeypot on a local computer | Done 25 December 2026 |
| 3. Azure and Terraform | Done 25 December 2026 |
| 4. Storage outside the server | Done 25 December 2026 |
| 5. Website with statistics | Published 27 December 2026 |
| 6. Final README | Written 27 December 2026 |

## 1. Architecture and cost

**Goal:** agree on a design that fits the 100 USD Azure for Students credit before writing code.

| Decision | Why | Alternative |
|---|---|---|
| Own SSH server in Python, using AsyncSSH | Small enough to explain fully. It has no shell, so there is much less to misuse. | Cowrie, a ready-made honeypot. It also records the commands attackers type, but needs more securing. |
| Terraform runs from David's computer | The repository is public, so GitHub should not be able to change anything in Azure. | Deploying from GitHub Actions |
| Blob Storage and GitHub Pages, planned for steps 4 and 5 | Cheap and simple, and the website can outlive the Azure credit. | A SQL database and a web app in Azure |

## 2. Honeypot on a local computer

**Result:** a fake SSH server in Docker that records each password attempt and always says no
([PR 1](https://github.com/davidbgotten/azure-honeypot/pull/1)). GitHub Actions runs the tests on
every change.

- The container runs without root and can only write to its data folder.
- Limits on connections, attempts and log size keep a flood of attempts from filling the disk.
- Logs contain IP addresses, which can be personal data, so Git ignores them.

**Problem: the third password was missing.** In David's manual test, SSH asked for a password three
times, but only two attempts were recorded. The cause was almost certainly the 30 second login limit:
waiting equally long gave the same result, while fast attempts were all recorded. The limit is now 120
seconds, the OpenSSH default. In a new test, all three attempts were recorded.

**Learned:** the automated tests typed faster than a person does, so they did not reveal this.

## 3. Azure and Terraform

### Budget first

A monthly budget of 10 USD with email alerts at 50, 80 and 100 percent was the first thing created
([PR 2](https://github.com/davidbgotten/azure-honeypot/pull/2)). It has its own Terraform folder, so
it stays when the server is deleted. A budget only warns; it does not stop spending. No alert has been
triggered yet, so the emails themselves are untested.

**Problem: the wrong subscription was selected.** The account also had access to a subscription paid
for by the school. This was discovered before anything was created. Terraform now requires the
subscription ID to be set explicitly, and stops unless the subscription is Azure for Students.

### Choosing a region

| Region | Result |
|---|---|
| Sweden Central, the first plan | Not allowed for this subscription |
| Germany West Central | Allowed, but blocked for the small server sizes that were checked |
| **Belgium Central** | **Chosen:** the server size is available and the quota is large enough |

**Learned:** an allowed region does not mean that every server size is available there. Both were
checked with read-only commands before creating the server.

### The server

One small Ubuntu server in its own network
([PR 3](https://github.com/davidbgotten/azure-honeypot/pull/3)).

- **It cannot be used to attack others.** One switch, `honeypot_open`, has two positions. Closed: the
  internet cannot reach the honeypot, and the server can download software. Open: the internet can
  reach it, and new outgoing connections are blocked.
- **Admin access is separate.** The real SSH server uses another port, accepts one IP address, and
  requires a key.
- **Estimated cost:** about 6 USD per month within the free server hours, 14 without. The actual cost
  is not known yet.

**Problem: DNS got past the container's firewall.** The setup was first tested on a local virtual
machine. Connections from the container were blocked, but Docker still looked up names on its behalf.
That could have been used to send data out. Pointing the container's DNS at itself closed the gap.

### Going live

On 25 December 2026, David created the server with the honeypot closed, logged in through the admin
port, and checked that the installation was finished and the container was running. He then opened it
at 19:07 Norwegian time. The Terraform plan showed one change, the firewall, and no replaced server.

His own test over the internet was rejected and recorded.

**Changed from the plan:** storage was meant to come before opening. The honeypot was opened first, to
start collecting data early. Until step 4 was finished, the attempts existed only on the server, so
replacing or deleting it would have lost them.

## 4. Storage outside the server

**Goal:** keep the login attempts even if the server is deleted or the Azure credit runs out, without
storing IP addresses.

**Result:** a Python script on David's computer fetches the logs through the admin port, removes the IP
addresses, saves one file per day and uploads the files to private Azure Storage
([PR 5](https://github.com/davidbgotten/azure-honeypot/pull/5)). David created the storage with
Terraform and ran the script on Windows. The first attempts are saved in both places. The server was
not changed.

| Decision | Why | Alternative |
|---|---|---|
| The computer fetches the logs | The server needs no Azure access and no new opening in the firewall, so someone who breaks into it cannot reach the storage. | The server uploads them itself. That is automatic, but gives an attacker more to misuse. |
| IP addresses become a country and a daily number | The website needs countries and counts, not addresses. | Storing addresses for 30 days. That would allow following an attacker from day to day. |
| Countries are looked up in a downloaded database | No address is sent to anyone. | An online lookup service |
| Sign-in with a personal Azure account, access keys turned off | There is no key that can leak. | A storage access key |
| Separate Terraform folder and resource group | The data stays when the server is deleted, and changes here cannot replace the server. | Adding the storage to the server's folder |

**The price:** the script must be run by hand at least every other week, since the server deletes logs
after about 30 days.

**Problem: a country called ZZ.** The first test against the real country database showed that it uses
the code ZZ for unknown addresses, which its description did not mention. The website would have shown
it as a country. The script now stores such addresses as unknown.

**Learned:** test with the real data source, not only with examples made for the tests.

## 5. Website with statistics

**Goal:** show when the attacks come, from where, and what they try, without publishing personal data.

**Result:** a Python script builds one HTML file with totals from the stored attempts
([PR 7](https://github.com/davidbgotten/azure-honeypot/pull/7)). David wrote `top_values()`, which
makes the lists of user names and passwords
([PR 8](https://github.com/davidbgotten/azure-honeypot/pull/8)). It started as an exercise with seven
failing tests.

| Decision | Why | Alternative |
|---|---|---|
| A finished file, built on David's computer | Nothing to run, pay for or attack. The page cannot reach the stored attempts. | A web app that reads from Azure Storage |
| A user name or password needs three different addresses on the same day to be listed | It then comes from a list that attackers share, and is less likely to be about one person. | Showing every value. Someone's email address could end up on the page. |
| Email addresses and IP addresses are never listed | Attackers may try the server's own address as a password. | Relying on the rule above alone |
| Text from attackers is escaped, and only the page's own script may run | A password can be a piece of HTML. | Escaping alone, with no second barrier |
| David's own test is left out | It is not an attack. | Counting everything |

**Known limitation:** a real name that many attackers try would be listed, so the page must be looked
through before it is published.

### Publishing

On 27 December 2026, David built the page with real data, looked through it, and published it at
<https://davidbgotten.github.io/azure-honeypot/>. It showed 5,948 attempts. The 4 attempts regarded as
David's own test are not included.

`website/publish.py` builds the page, opens it, and asks before anything leaves the computer
([PR 10](https://github.com/davidbgotten/azure-honeypot/pull/10)). It uploads only the finished page, to
a separate branch.

**Problem: the published page was not found.** GitHub Pages answered 404. On Windows, Python had added an
invisible character to the end of the file name, so there was no file called exactly `index.html`
([PR 11](https://github.com/davidbgotten/azure-honeypot/pull/11)).

**Learned:** the tests passed because they only ran on Linux. They now also run on Windows, where the
scripts are used.

## 6. Final README

**Goal:** let a reader understand the project, its results and its choices in a few minutes.

**Result:** the [README](../README.md) now starts with the live page and the first numbers, followed by
the design, the choices and what they cost. Setup details stay in the guide for each part.

## Template for the next step

```
## N. Name of the step

**Goal:** one sentence.

**Result:** what exists now, with a link to the pull request.

**Decisions:** what was chosen, why, and what was rejected.

**Problem:** what happened, the cause, and the fix.

**Learned:** one or two sentences.
```

This repository is public. Never include IP addresses, email addresses, subscription IDs, keys or raw
log lines, and hide them in screenshots.
