output "subscription_name" {
  description = "The subscription the storage belongs to. Check it before approving a plan."
  value       = data.azurerm_subscription.current.display_name
}

output "storage_account" {
  description = "Name of the storage account. tools/collect.py reads it."
  value       = azurerm_storage_account.data.name
}

output "container" {
  description = "Name of the container. tools/collect.py reads it."
  value       = azurerm_storage_container.attempts.name
}
