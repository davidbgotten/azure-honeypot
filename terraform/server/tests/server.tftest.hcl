# The provider is mocked, so these tests need no Azure login and create nothing

mock_provider "azurerm" {
  mock_data "azurerm_subscription" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000000"
      display_name = "Test subscription"
      quota_id     = "AzureForStudents_2018-01-01"
    }
  }
}

variables {
  subscription_id       = "00000000-0000-0000-0000-000000000000"
  admin_ip              = "203.0.113.10"
  admin_public_key_path = "tests/test-only.pub" # its private key was deleted
}

run "closed_by_default" {
  command = plan

  assert {
    condition = [
      for r in azurerm_network_security_group.honeypot.security_rule : "${r.source_address_prefix} ${r.destination_port_range}"
      if r.direction == "Inbound" && r.access == "Allow"
    ] == ["203.0.113.10/32 50022"]
    error_message = "Only the admin port must be reachable, and only from admin_ip."
  }

  assert {
    condition = [
      for r in azurerm_network_security_group.honeypot.security_rule : r.destination_port_ranges
      if r.direction == "Outbound" && r.access == "Allow"
    ] == [toset(["80", "443"])]
    error_message = "Only web traffic must be allowed out while installing."
  }
}

run "open_to_attackers" {
  command = plan

  variables {
    honeypot_open = true
  }

  assert {
    condition = toset([
      for r in azurerm_network_security_group.honeypot.security_rule : "${r.source_address_prefix} ${r.destination_port_range}"
      if r.direction == "Inbound" && r.access == "Allow"
    ]) == toset(["203.0.113.10/32 50022", "Internet 22"])
    error_message = "Only port 22 must be open to everyone. The admin port must stay limited to admin_ip."
  }

  assert {
    condition = length([
      for r in azurerm_network_security_group.honeypot.security_rule : r
      if r.direction == "Outbound" && r.access == "Allow"
    ]) == 0
    error_message = "The server must not be able to start connections while attackers can reach it."
  }
}

run "everything_else_is_denied" {
  command = plan

  assert {
    condition = toset([
      for r in azurerm_network_security_group.honeypot.security_rule : r.direction
      if r.access == "Deny" && r.priority == 4096 && r.protocol == "*" && r.source_address_prefix == "*" && r.destination_address_prefix == "*" && r.destination_port_range == "*"
    ]) == toset(["Inbound", "Outbound"])
    error_message = "The last rule in each direction must deny everything."
  }
}

run "server_has_no_secrets_or_azure_access" {
  command = plan

  assert {
    condition     = length(azurerm_linux_virtual_machine.honeypot.identity) == 0
    error_message = "The server must not have an Azure identity."
  }

  assert {
    condition     = azurerm_linux_virtual_machine.honeypot.disable_password_authentication
    error_message = "Password login must be disabled on the real SSH server."
  }

  assert {
    condition     = azurerm_linux_virtual_machine.honeypot.zone == null
    error_message = "The subscription cannot create this size in an availability zone."
  }
}

run "setup_file_is_valid" {
  command = plan

  assert {
    condition     = startswith(base64decode(azurerm_linux_virtual_machine.honeypot.custom_data), "#cloud-config\n")
    error_message = "cloud-init ignores the file unless this is the first line."
  }

  assert {
    condition = strcontains(
      join("\n", [for f in yamldecode(base64decode(azurerm_linux_virtual_machine.honeypot.custom_data)).write_files : f.content if f.path == "/etc/ssh/sshd_config.d/10-admin.conf"]),
      "Port 50022\n"
    )
    error_message = "The real SSH server must listen on the admin port."
  }
}

run "rejects_address_range" {
  command = plan

  variables {
    admin_ip = "0.0.0.0/0"
  }

  expect_failures = [var.admin_ip]
}

run "rejects_everyone_as_admin" {
  command = plan

  variables {
    admin_ip = "0.0.0.0"
  }

  expect_failures = [var.admin_ip]
}

run "rejects_private_admin_address" {
  command = plan

  variables {
    admin_ip = "192.168.1.20"
  }

  expect_failures = [var.admin_ip]
}

run "rejects_private_key" {
  command = plan

  variables {
    admin_public_key_path = "~/.ssh/azure-honeypot"
  }

  expect_failures = [var.admin_public_key_path]
}

run "rejects_branch_name_as_commit" {
  command = plan

  variables {
    app_commit = "main"
  }

  expect_failures = [var.app_commit]
}

run "rejects_other_kinds_of_subscription" {
  command = plan

  override_data {
    target = data.azurerm_subscription.current
    values = {
      quota_id = "EnterpriseAgreement_2014-09-01"
    }
  }

  expect_failures = [azurerm_resource_group.honeypot]
}
