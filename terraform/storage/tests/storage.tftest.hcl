# The provider is mocked, so these tests need no Azure login and create nothing

mock_provider "azurerm" {
  mock_data "azurerm_subscription" {
    defaults = {
      display_name = "Test subscription"
      quota_id     = "AzureForStudents_2018-01-01"
    }
  }

  mock_data "azurerm_client_config" {
    defaults = {
      object_id = "11111111-1111-1111-1111-111111111111"
    }
  }
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000000"
}

run "nothing_is_public" {
  command = plan

  assert {
    condition     = !azurerm_storage_account.data.allow_nested_items_to_be_public && azurerm_storage_container.attempts.container_access_type == "private"
    error_message = "The attempts must not be readable without signing in."
  }

  assert {
    condition     = !azurerm_storage_account.data.shared_access_key_enabled && !azurerm_storage_account.data.local_user_enabled
    error_message = "Access keys and local users must be off."
  }
}

run "only_you_get_access" {
  command = plan

  assert {
    condition     = azurerm_role_assignment.uploader.principal_id == "11111111-1111-1111-1111-111111111111"
    error_message = "The role must go to the person running Terraform."
  }
}

run "account_name_is_valid" {
  command = plan

  assert {
    condition     = can(regex("^[a-z0-9]{3,24}$", azurerm_storage_account.data.name))
    error_message = "Azure only allows 3 to 24 lowercase letters and digits."
  }
}

run "survives_deleting_the_server" {
  command = plan

  assert {
    condition     = azurerm_resource_group.data.name != "honeypot-rg"
    error_message = "The data must not be in the server's resource group."
  }
}

run "rejects_other_kinds_of_subscription" {
  command = plan

  override_data {
    target = data.azurerm_subscription.current
    values = {
      quota_id = "EnterpriseAgreement_2014-09-01"
    }
  }

  expect_failures = [azurerm_resource_group.data]
}
