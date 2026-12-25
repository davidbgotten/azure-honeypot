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
az account list --output table
Copy-Item terraform.tfvars.example terraform.tfvars
```

Put your email address and the ID of your Azure for Students subscription in `terraform.tfvars`.
The list may also show a subscription owned by your school. Do not use that one: `terraform plan`
stops with an error if the subscription is not Azure for Students.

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

`terraform.tfvars` and `terraform.tfstate` contain your email address and subscription ID. Both are
ignored by Git. Keep the state file: Terraform needs it to know what it has created. Do not post plan
output publicly, since it shows the same details.
