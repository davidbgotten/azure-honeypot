data "azurerm_subscription" "current" {}

# The person running Terraform
data "azurerm_client_config" "current" {}

# A group of its own, so that deleting the server does not delete the collected data
resource "azurerm_resource_group" "data" {
  name     = "honeypot-data-rg"
  location = var.location

  lifecycle {
    # The quota ID tells which offer a subscription belongs to
    precondition {
      condition     = startswith(data.azurerm_subscription.current.quota_id, "AzureForStudents_")
      error_message = "This is not an Azure for Students subscription. Check subscription_id in terraform.tfvars."
    }
  }
}

resource "azurerm_storage_account" "data" {
  # Must be unique in all of Azure. The hash gives the same name every time, but does not reveal the ID.
  name                = "honeypot${substr(sha256(lower(var.subscription_id)), 0, 12)}"
  location            = azurerm_resource_group.data.location
  resource_group_name = azurerm_resource_group.data.name

  # The cheapest kind: three copies in one data centre. There is also a copy on your computer.
  account_tier             = "Standard"
  account_replication_type = "LRS"

  # Nobody can read anything without signing in, and there are no keys that can leak
  allow_nested_items_to_be_public  = false
  shared_access_key_enabled        = false
  local_user_enabled               = false
  cross_tenant_replication_enabled = false
  https_traffic_only_enabled       = true
  min_tls_version                  = "TLS1_2"
}

# A container is like a folder at the top level
resource "azurerm_storage_container" "attempts" {
  name                  = "attempts"
  storage_account_id    = azurerm_storage_account.data.id
  container_access_type = "private"
}

# Owning a subscription does not give access to the contents of its files. This does, for you only.
resource "azurerm_role_assignment" "uploader" {
  scope                = azurerm_storage_container.attempts.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = data.azurerm_client_config.current.object_id
}
