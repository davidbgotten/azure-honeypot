terraform {
  required_version = ">= 1.17.0, < 2.0.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
  }
}

# Set explicitly, because the Azure CLI may default to another subscription, such as a school's
provider "azurerm" {
  features {}
  subscription_id = var.subscription_id

  # Registering changes the subscription, even during "terraform plan". The README has a command
  # for it instead, so that plan never changes anything.
  resource_provider_registrations = "none"
}
