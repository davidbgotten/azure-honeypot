output "subscription_name" {
  description = "The subscription the server belongs to. Check it before approving a plan."
  value       = data.azurerm_subscription.current.display_name
}

output "honeypot_status" {
  description = "Whether attackers can reach the honeypot."
  value       = var.honeypot_open ? "OPEN: port 22 is reachable from the whole internet" : "CLOSED: only the admin port is reachable, from admin_ip"
}

output "public_ip" {
  description = "Address of the server."
  value       = azurerm_public_ip.honeypot.ip_address
}

output "admin_port" {
  description = "Port of the real SSH server."
  value       = local.admin_port
}

output "admin_user" {
  description = "User name on the real SSH server."
  value       = local.admin_user
}

output "vm_id" {
  description = "Full ID of the server, including the subscription, for Azure CLI commands."
  value       = azurerm_linux_virtual_machine.honeypot.id
}
