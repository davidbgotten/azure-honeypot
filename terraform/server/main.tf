locals {
  honeypot_port = 22
  admin_port    = 50022
  admin_user    = "vmadmin"
}

data "azurerm_subscription" "current" {}

# Everything is in this group, so deleting it deletes everything except the budget
resource "azurerm_resource_group" "honeypot" {
  name     = "honeypot-rg"
  location = var.location

  lifecycle {
    # The quota ID tells which offer a subscription belongs to
    precondition {
      condition     = startswith(data.azurerm_subscription.current.quota_id, "AzureForStudents_")
      error_message = "This is not an Azure for Students subscription. Check subscription_id in terraform.tfvars."
    }
  }
}

# There is no "identity" block, so the server has no access to anything else in Azure.
# There is no "zone" either, because the subscription cannot use zones for this size.
resource "azurerm_linux_virtual_machine" "honeypot" {
  name                  = "honeypot-vm"
  computer_name         = "srv01"
  location              = azurerm_resource_group.honeypot.location
  resource_group_name   = azurerm_resource_group.honeypot.name
  size                  = var.vm_size
  network_interface_ids = [azurerm_network_interface.honeypot.id]

  admin_username                  = local.admin_user
  disable_password_authentication = true

  admin_ssh_key {
    username   = local.admin_user
    public_key = file(pathexpand(var.admin_public_key_path))
  }

  secure_boot_enabled = true
  vtpm_enabled        = true

  source_image_reference {
    publisher = "Canonical"
    offer     = "ubuntu-24_04-lts"
    sku       = "server"
    version   = "latest"
  }

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = "StandardSSD_LRS"
    disk_size_gb         = 32
  }

  # Runs once, on first boot. Changing it replaces the server and everything stored on it.
  custom_data = base64encode(templatefile("${path.module}/cloud-init.yaml.tftpl", {
    admin_port    = local.admin_port
    honeypot_port = local.honeypot_port
    app_commit    = var.app_commit
  }))

  # The firewall must be in place before the server starts
  depends_on = [azurerm_subnet_network_security_group_association.honeypot]
}
