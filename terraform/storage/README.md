# Storage for collected attempts

Creates private cloud storage, and explains how login attempts get from the server to it.
The [server](../server/README.md) must be running first.

```mermaid
flowchart LR
    server[Honeypot server] -- "1. logs, over admin SSH" --> pc[tools/collect.py on your computer]
    pc -- "2. without IP addresses" --> disk[(data/attempts)]
    disk -- "3. the same files" --> azure[(Azure Storage)]
```

## Why your computer fetches the logs

The server could have uploaded them itself, but would then need a key or an Azure identity, and an
opening in the firewall. Someone who broke into the server could use both. Here the server has no
access to the storage and does not know that it exists. Nothing on it has to change either.

The price is that someone has to run the script. The server deletes logs after about 30 days, so run
it **at least every other week**.

## What is stored

One file per day, `attempts-2027-01-15.jsonl`, with one JSON object per line:

```json
{"timestamp": "2027-01-15T10:00:00.000+00:00", "source": 1, "country": "NO", "username": "root", "password": "123456", "client_version": "SSH-2.0-Go"}
```

**IP addresses are not stored**, because they can be personal data. The script keeps them in memory
only, and replaces each one with:

- `country`, looked up in a database on your computer, so no address is sent to anyone. `null` means
  unknown. It is where the address is registered, which is not always where the attacker is.
- `source`, a number that counts the addresses of that day: 1, 2, 3 and so on. It shows how many
  attackers there were, but cannot be turned back into an address or followed from day to day.

This cannot be undone: once the server has deleted a log, its addresses are gone.

User names and passwords are stored as they were typed. They can contain personal data too, such as
an email address, so the files are private and only totals should be published.

## Files

| File | Contents |
|---|---|
| `main.tf` | A resource group, the storage account, a container and your access to it |
| `variables.tf`, `outputs.tf` | Settings, and values that the script reads |
| `tests/` | Tests that run without Azure |
| `../../tools/collect.py` | The script |

## Cost

List prices for Belgium Central in December 2026: 0.02 USD per GB per month, and 0.054 USD per 10,000
uploads. That is a few cents per month here.

## Set up

Run in PowerShell from this folder.

1. Create the settings file and fill in your subscription ID.

   ```
   Copy-Item terraform.tfvars.example terraform.tfvars
   ```

2. Let the subscription use the service. This is free and creates nothing. Repeat `show` until it says
   `Registered`.

   ```
   az provider register --namespace Microsoft.Storage --subscription "<subscription ID>"
   az provider show --namespace Microsoft.Storage --subscription "<subscription ID>" --query registrationState
   ```

3. See what would be created. It should end with `4 to add, 0 to change, 0 to destroy`.

   ```
   terraform init
   terraform plan
   ```

4. Create it. The server is not affected, because it belongs to another folder with its own state.

   ```
   terraform apply
   ```

## Collect

Run from the top folder of the repository. Requires Python 3.11 or newer.

```
python tools/collect.py
```

It asks for the passphrase of your SSH key, and prints the number of attempts per day. Run it as often
as you like: it continues from the newest day it has, and fetches that day again in case it has grown.

- `--local-only` saves on your computer without uploading. It works before the storage exists.
- If the upload fails with a permission error right after `apply`, wait some minutes. Azure needs time
  to activate your access. The next run uploads everything that is missing.

The files in `data/attempts` are complete, and are what you keep when the Azure credit is used up.
Git ignores the folder, so it is not backed up anywhere else.

**Before you replace or delete the server, run the script**, since the logs on it are lost.

## Delete

```
terraform destroy
```

This deletes the files in Azure, but not those on your computer. Deleting the server does not delete
the storage. Without Terraform, delete the resource group `honeypot-data-rg` in the Azure portal.

## Security

- **Private:** no public access, and no access keys that can leak. You sign in with `az login`.
- **Least access:** only you can read and write the attempts, and only in this one container.
- **One direction:** your computer connects to the server, never the other way.

Country data: [IP Geolocation by DB-IP](https://db-ip.com), licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A web page that shows countries must
include this link.
