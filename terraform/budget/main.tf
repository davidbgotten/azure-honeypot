data "azurerm_subscription" "current" {}

# A budget only sends alerts. It never stops resources or blocks spending.
resource "azurerm_consumption_budget_subscription" "monthly" {
  name            = "monthly-budget"
  subscription_id = data.azurerm_subscription.current.id
  amount          = var.monthly_budget
  time_grain      = "Monthly"

  time_period {
    # Azure requires the first day of a month
    start_date = formatdate("YYYY-MM-01'T'00:00:00Z", plantimestamp())
  }

  dynamic "notification" {
    for_each = var.alert_thresholds

    content {
      enabled        = true
      threshold      = notification.value
      threshold_type = "Actual"
      operator       = "GreaterThanOrEqualTo"
      contact_emails = [var.alert_email]
    }
  }

  lifecycle {
    # Without this, the budget would be replaced every time the month changes
    ignore_changes = [time_period]

    # The quota ID tells which offer a subscription belongs to
    precondition {
      condition     = startswith(data.azurerm_subscription.current.quota_id, "AzureForStudents_")
      error_message = "This is not an Azure for Students subscription. Check subscription_id in terraform.tfvars."
    }
  }
}
