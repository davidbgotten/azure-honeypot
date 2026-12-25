variable "subscription_id" {
  description = "ID of the Azure for Students subscription. Set it in terraform.tfvars, which is not committed."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be an ID like 00000000-0000-0000-0000-000000000000."
  }
}

variable "admin_ip" {
  description = "The only public IPv4 address that can reach the admin port. Set it in terraform.tfvars."
  type        = string

  validation {
    # cidrhost rejects anything that is not one plain address, such as 0.0.0.0/0
    condition     = can(cidrhost("${var.admin_ip}/32", 0)) && !can(regex(":", var.admin_ip)) && var.admin_ip != "0.0.0.0"
    error_message = "admin_ip must be a single IPv4 address, without a /suffix."
  }

  validation {
    condition     = !can(regex("^(10|127|192\\.168|172\\.(1[6-9]|2[0-9]|3[01]))\\.", var.admin_ip))
    error_message = "admin_ip is a private address. Use the public address that websites see."
  }
}

variable "admin_public_key_path" {
  description = "Path to the public half of the admin SSH key. The private half never leaves your computer."
  type        = string
  default     = "~/.ssh/azure-honeypot.pub"

  validation {
    condition     = endswith(var.admin_public_key_path, ".pub")
    error_message = "admin_public_key_path must point to the .pub file, never to the private key."
  }
}

variable "honeypot_open" {
  description = <<-EOT
    false: port 22 is closed to the internet, and the server can download software.
    true:  port 22 is open to the whole internet, and the server cannot start connections out.
  EOT
  type        = bool
  default     = false
}

variable "app_commit" {
  description = "Full commit SHA of the honeypot code to install. Changing it replaces the server."
  type        = string
  default     = "83de11325571c6464e56ffa8296089ee0a745a8d"

  validation {
    condition     = can(regex("^[0-9a-f]{40}$", var.app_commit))
    error_message = "app_commit must be a full commit SHA of 40 characters."
  }
}

variable "location" {
  description = "Azure region. Azure for Students only allows a few."
  type        = string
  default     = "belgiumcentral"
}

variable "vm_size" {
  description = "Server size. Standard_B2ats_v2 has 750 free hours per month for the first 12 months."
  type        = string
  default     = "Standard_B2ats_v2"
}
