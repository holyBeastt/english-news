# Cloud-agnostic Terraform starter (optional initially).
# Confirm target VPS/cloud provider before adding provider-specific compute resources.

terraform {
  required_version = ">= 1.6.0"
}

locals {
  allowed_public_ports = [22, 80, 443]
  internal_only_ports  = [5432, 6379, 8000, 3000]
}

output "firewall_policy_summary" {
  value = {
    expose_publicly = local.allowed_public_ports
    keep_internal   = local.internal_only_ports
  }
}
