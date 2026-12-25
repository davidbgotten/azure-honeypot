# Monthly budget

Sends an email when the subscription has used 50, 80 and 100 percent of the monthly budget
(10 by default, in the subscription's billing currency). The budget itself is free.

**A budget only sends alerts. It does not stop anything.** Cost data is delayed, so an email can
arrive a day or more after the money was spent.

**Azure for Students:** Microsoft's documentation is inconsistent. The
[Education Hub](https://learn.microsoft.com/azure/education-hub/navigate-costs) recommends budgets,
but the [Cost Management offer list](https://learn.microsoft.com/azure/cost-management-billing/costs/understand-cost-mgt-data)
marks the offer as unsupported. If Azure rejects the budget, or no costs show up in Cost Management,
follow the remaining credit in the Education Hub in the Azure portal instead.

## Set up

Requires [Terraform](https://developer.hashicorp.com/terraform/install) and the
[Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli). Run in PowerShell from this folder:

```
az login
az account show --query name
Copy-Item terraform.tfvars.example terraform.tfvars
```

Put your own address in `terraform.tfvars`. If the wrong subscription is active, switch with
`az account set --subscription "<name>"`.

```
terraform init
terraform plan
```

`plan` changes nothing in Azure. It should end with `1 to add, 0 to change, 0 to destroy`, and
`subscription_name` should be the student subscription. Then create the budget:

```
terraform apply
```

Terraform shows the plan again and only continues if you type `yes`.

## Delete

```
terraform destroy
```

This deletes the budget and nothing else. Without Terraform, delete it in the Azure portal under
**Cost Management > Budgets**.

## Private files

`terraform.tfvars` and `terraform.tfstate` contain your email address, and the state also contains
the subscription ID. Both are ignored by Git. Keep the state file: Terraform needs it to know what
it has created. Do not post plan output publicly, since it shows the same details.
