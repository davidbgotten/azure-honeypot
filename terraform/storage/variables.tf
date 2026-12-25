variable "subscription_id" {
  description = "ID of the Azure for Students subscription. Set it in terraform.tfvars, which is not committed."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be an ID like 00000000-0000-0000-0000-000000000000."
  }
}

variable "location" {
  description = "Azure region. Azure for Students only allows a few."
  type        = string
  default     = "belgiumcentral"
}
