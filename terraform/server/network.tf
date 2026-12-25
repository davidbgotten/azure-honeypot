# A network of its own, with no peering or VPN to any other network
resource "azurerm_virtual_network" "honeypot" {
  name                = "honeypot-vnet"
  location            = azurerm_resource_group.honeypot.location
  resource_group_name = azurerm_resource_group.honeypot.name
  address_space       = ["10.20.0.0/24"]
}

resource "azurerm_subnet" "honeypot" {
  name                            = "honeypot-subnet"
  resource_group_name             = azurerm_resource_group.honeypot.name
  virtual_network_name            = azurerm_virtual_network.honeypot.name
  address_prefixes                = ["10.20.0.0/28"]
  default_outbound_access_enabled = false
}

# The firewall. Rules are checked from the lowest priority number, and the first match decides.
# It is stateful: replies to an allowed connection always get through.
resource "azurerm_network_security_group" "honeypot" {
  name                = "honeypot-nsg"
  location            = azurerm_resource_group.honeypot.location
  resource_group_name = azurerm_resource_group.honeypot.name

  security_rule {
    name                       = "AllowAdminSsh"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_address_prefix      = "${var.admin_ip}/32"
    source_port_range          = "*"
    destination_address_prefix = "*"
    destination_port_range     = local.admin_port
  }

  security_rule {
    name                       = "HoneypotSsh"
    priority                   = 110
    direction                  = "Inbound"
    access                     = var.honeypot_open ? "Allow" : "Deny"
    protocol                   = "Tcp"
    source_address_prefix      = "Internet"
    source_port_range          = "*"
    destination_address_prefix = "*"
    destination_port_range     = local.honeypot_port
  }

  # Azure's built-in rules would otherwise allow traffic from the virtual network
  security_rule {
    name                       = "DenyAllInbound"
    priority                   = 4096
    direction                  = "Inbound"
    access                     = "Deny"
    protocol                   = "*"
    source_address_prefix      = "*"
    source_port_range          = "*"
    destination_address_prefix = "*"
    destination_port_range     = "*"
  }

  # Web traffic, for installing and updating. Only while attackers cannot reach the honeypot.
  security_rule {
    name                       = "WebOutbound"
    priority                   = 100
    direction                  = "Outbound"
    access                     = var.honeypot_open ? "Deny" : "Allow"
    protocol                   = "Tcp"
    source_address_prefix      = "*"
    source_port_range          = "*"
    destination_address_prefix = "Internet"
    destination_port_ranges    = ["80", "443"]
  }

  # Azure's built-in rules would otherwise allow all traffic out
  security_rule {
    name                       = "DenyAllOutbound"
    priority                   = 4096
    direction                  = "Outbound"
    access                     = "Deny"
    protocol                   = "*"
    source_address_prefix      = "*"
    source_port_range          = "*"
    destination_address_prefix = "*"
    destination_port_range     = "*"
  }
}

resource "azurerm_subnet_network_security_group_association" "honeypot" {
  subnet_id                 = azurerm_subnet.honeypot.id
  network_security_group_id = azurerm_network_security_group.honeypot.id
}

resource "azurerm_public_ip" "honeypot" {
  name                = "honeypot-ip"
  location            = azurerm_resource_group.honeypot.location
  resource_group_name = azurerm_resource_group.honeypot.name
  allocation_method   = "Static"
  sku                 = "Standard"
}

resource "azurerm_network_interface" "honeypot" {
  name                = "honeypot-nic"
  location            = azurerm_resource_group.honeypot.location
  resource_group_name = azurerm_resource_group.honeypot.name

  ip_configuration {
    name                          = "primary"
    subnet_id                     = azurerm_subnet.honeypot.id
    private_ip_address_allocation = "Dynamic"
    public_ip_address_id          = azurerm_public_ip.honeypot.id
  }
}
