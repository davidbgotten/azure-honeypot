# Honeypot server

Creates one small Ubuntu server in its own network, running the honeypot from this repository.
Set up the [budget](../budget/README.md) first.

```mermaid
flowchart LR
    attackers([Internet]) -- "22, only when open" --> fw{Azure firewall}
    you([Your IP address]) -- "50022, key only" --> fw
    subgraph net [Separate network]
        subgraph vm [Server]
            fake[Honeypot container]
            real[Real SSH server]
        end
    end
    fw --> fake
    fw --> real
```

## Two modes

`honeypot_open` in `terraform.tfvars` decides which connections may be started:

| `honeypot_open` | Internet to port 22 | You to port 50022 | Server to the internet |
|---|---|---|---|
| `false` (default) | blocked | allowed | web only, to install and update |
| `true` | allowed | allowed | blocked |

So the server can never both be reachable by attackers and start connections to others. Replies to
connections made from outside still work, because the firewall remembers them.

## Files

| File | Contents |
|---|---|
| `main.tf` | The resource group and the server |
| `network.tf` | The network, the firewall rules and the public address |
| `cloud-init.yaml.tftpl` | What the server does the first time it starts |
| `variables.tf` | Settings, with validation |
| `outputs.tf` | Values shown after `terraform apply` |
| `tests/` | Tests that run without Azure |

## Cost

List prices for Belgium Central in December 2026, in USD per month of 730 hours:

| | Price |
|---|---|
| Server, `Standard_B2ats_v2` | 0 within the free hours, otherwise 7.88 |
| Public IP address | 3.65 |
| 32 GB disk | 2.40 |
| **Total** | **6.05, or 13.93 without the free hours** |

Azure for Students includes 750 free hours per month of this size for 12 months. Check in the
Education Hub or Cost Management after a few days that the server really costs nothing. Without the
free hours, 100 USD lasts about seven months.

## Set up

Run in PowerShell from this folder.

1. Create an SSH key for this server only. Choose a passphrase when asked.

   ```
   ssh-keygen -t ed25519 -f "$HOME\.ssh\azure-honeypot"
   ```

2. Create the settings file. Fill in your subscription ID, and the IP address from the last command.

   ```
   Copy-Item terraform.tfvars.example terraform.tfvars
   Invoke-RestMethod https://api.ipify.org
   ```

3. Let the subscription use the services. This is free and creates nothing. Repeat `show` until both
   say `Registered`.

   ```
   az provider register --namespace Microsoft.Compute --subscription "<subscription ID>"
   az provider register --namespace Microsoft.Network --subscription "<subscription ID>"
   az provider show --namespace Microsoft.Compute --subscription "<subscription ID>" --query registrationState
   az provider show --namespace Microsoft.Network --subscription "<subscription ID>" --query registrationState
   ```

4. See what would be created. `plan` changes nothing. It should end with
   `8 to add, 0 to change, 0 to destroy`, and `honeypot_status` should say `CLOSED`.

   ```
   terraform init
   terraform plan
   ```

5. Create it. **Costs start here.**

   ```
   terraform apply
   ```

## Check the server before opening it

Log in to the real SSH server:

```
ssh -i "$HOME\.ssh\azure-honeypot" -p 50022 "vmadmin@$(terraform output -raw public_ip)"
```

Installation takes some minutes. The server may restart once at the end, which ends your session.
Then log in again. On the server:

```
cloud-init status --wait
sudo docker ps
```

The first should say `status: done`, the second should show one container that is `Up`. If not, see
`/var/log/cloud-init-output.log`, and do not open the honeypot.

## Open and close the honeypot

Set `honeypot_open = true` in `terraform.tfvars` and run `terraform apply`. The plan should say
`0 to add, 1 to change, 0 to destroy`. Within minutes, strangers will start trying to log in.

To close it, set it back to `false` and apply again. Azure applies firewall changes to new
connections only, so a connection that is already open can last until it times out.

**Security updates** cannot be downloaded while the honeypot is open. Once a month, close it, run the
following on the server, log in again and check `sudo docker ps`, then open it:

```
sudo apt-get update && sudo apt-get upgrade --yes && sudo reboot
```

## If your own IP address changes

`ssh` then times out. Update `admin_ip` in `terraform.tfvars` and run `terraform apply`.

## Stop

```
az vm deallocate --ids (terraform output -raw vm_id)
az vm start --ids (terraform output -raw vm_id)
```

`deallocate` stops paying for the server, but not for the disk and the address, about 6 USD per month.
Shutting down from inside the server does not stop the cost of the server.

## Delete everything

```
terraform destroy
```

This deletes the server, **including all recorded attempts**, and the network. The budget and the
[storage](../storage/README.md) stay. Run `python tools/collect.py` first to keep the attempts.
Without Terraform, delete the resource group `honeypot-rg` in the Azure portal.

A changed `cloud-init.yaml.tftpl` or `app_commit` also replaces the server and deletes the attempts.
The plan then says `must be replaced`.

## Security

- **Separate:** its own resource group and network, no connection to other networks, no Azure
  identity, and no keys except the public half of the admin key.
- **Cannot attack others:** the Azure firewall blocks new connections out while the honeypot is open.
  A firewall on the server also blocks connections from the container, in both modes.
- **Admin access:** a separate port, open to one IP address, with an SSH key and no password.
- **Personal data:** recorded IP addresses are deleted from the server after about 30 days, and are
  never [stored](../storage/README.md) anywhere else.

Known limitation: Azure's own DNS and metadata addresses are not covered by ordinary firewall rules,
so the server itself can always reach them. The container cannot.

## Private files

`terraform.tfvars` and `terraform.tfstate` contain your IP address and subscription ID. Both are
ignored by Git. Keep the state file: Terraform needs it to know what it has created. Do not post plan
output publicly, since it shows the same details.
