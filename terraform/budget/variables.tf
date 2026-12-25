variable "subscription_id" {
  description = "ID of the Azure for Students subscription. Set it in terraform.tfvars, which is not committed."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be an ID like 00000000-0000-0000-0000-000000000000."
  }
}

variable "alert_email" {
  description = "Address that receives the budget alerts. Set it in terraform.tfvars, which is not committed."
  type        = string

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.alert_email))
    error_message = "alert_email must be a valid email address."
  }
}

variable "monthly_budget" {
  description = "Budget per calendar month, in the subscription's billing currency (assumed to be USD)."
  type        = number
  default     = 10

  validation {
    condition     = var.monthly_budget > 0
    error_message = "monthly_budget must be greater than 0."
  }
}

variable "alert_thresholds" {
  description = "Percentages of the budget that trigger an email. Azure allows at most five."
  type        = set(number)
  default     = [50, 80, 100]

  validation {
    condition     = length(var.alert_thresholds) >= 1 && length(var.alert_thresholds) <= 5
    error_message = "alert_thresholds must have between one and five values."
  }
}
