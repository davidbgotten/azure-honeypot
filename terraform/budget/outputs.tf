output "subscription_name" {
  description = "The subscription the budget applies to. Check it before approving a plan."
  value       = data.azurerm_subscription.current.display_name
}
