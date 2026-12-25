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
  subscription_id = "00000000-0000-0000-0000-000000000000"
  alert_email     = "test@example.com"
}

run "default_budget" {
  command = plan

  assert {
    condition     = azurerm_consumption_budget_subscription.monthly.amount == 10
    error_message = "The default budget must be 10 per month."
  }

  assert {
    condition     = azurerm_consumption_budget_subscription.monthly.time_grain == "Monthly"
    error_message = "The budget must reset every month."
  }

  assert {
    condition     = endswith(azurerm_consumption_budget_subscription.monthly.time_period[0].start_date, "-01T00:00:00Z")
    error_message = "The budget must start on the first day of a month."
  }

  assert {
    condition = toset([
      for n in azurerm_consumption_budget_subscription.monthly.notification : n.threshold
    ]) == toset([50, 80, 100])
    error_message = "Alerts must be sent at 50, 80 and 100 percent."
  }

  assert {
    condition = alltrue([
      for n in azurerm_consumption_budget_subscription.monthly.notification :
      n.enabled && n.threshold_type == "Actual" && join(",", n.contact_emails) == "test@example.com"
    ])
    error_message = "Every alert must be enabled, follow actual cost and go to alert_email."
  }
}

run "rejects_invalid_email" {
  command = plan

  variables {
    alert_email = "not-an-address"
  }

  expect_failures = [var.alert_email]
}

run "rejects_zero_budget" {
  command = plan

  variables {
    monthly_budget = 0
  }

  expect_failures = [var.monthly_budget]
}

run "rejects_too_many_thresholds" {
  command = plan

  variables {
    alert_thresholds = [10, 20, 30, 40, 50, 60]
  }

  expect_failures = [var.alert_thresholds]
}

run "rejects_malformed_subscription_id" {
  command = plan

  variables {
    subscription_id = "not-an-id"
  }

  expect_failures = [var.subscription_id]
}

run "rejects_other_kinds_of_subscription" {
  command = plan

  override_data {
    target = data.azurerm_subscription.current
    values = {
      quota_id = "EnterpriseAgreement_2014-09-01"
    }
  }

  expect_failures = [azurerm_consumption_budget_subscription.monthly]
}
