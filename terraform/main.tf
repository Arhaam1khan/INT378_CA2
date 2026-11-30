terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile
}

variable "enable_aws_provisioning" {
  description = "Opt in to creating billable AWS resources. Keep false for local simulation and validation."
  type        = bool
  default     = false
}

variable "aws_action_approval" {
  description = "Guard value required by managed provisioning workflows. Never put credentials here."
  type        = string
  default     = ""
  sensitive   = true
}

variable "aws_profile" {
  description = "Explicit AWS CLI profile configured for IAM Identity Center or temporary credentials."
  type        = string
}

variable "aws_region" {
  description = "AWS region where the demo overflow instance will be created"
  type        = string
  default     = "ap-south-1"
  validation {
    condition     = var.aws_region == "ap-south-1"
    error_message = "The HYBRIDOPS classroom deployment is restricted to ap-south-1."
  }
}

variable "vpc_id" {
  description = "Existing VPC ID"
  type        = string
  default     = ""
}

variable "subnet_id" {
  description = "Existing public subnet ID with a route to an internet gateway"
  type        = string
  default     = ""
}

variable "ami_id" {
  description = "Current Amazon Linux 2023 AMI ID for the selected region and architecture"
  type        = string
  default     = ""
}

variable "instance_type" {
  type    = string
  default = "t3.micro"
}

variable "app_cidr" {
  description = "Your public IPv4 address with /32, allowed to access the demo site on TCP/80"
  type        = string
  default     = ""
  validation {
    condition = var.app_cidr == "" || (
      can(regex("^([0-9]{1,3}\\.){3}[0-9]{1,3}/32$", var.app_cidr)) &&
      can(cidrhost(var.app_cidr, 0))
    )
    error_message = "app_cidr must be your valid public IPv4 address with exactly /32."
  }
}

variable "vpc_cidr" {
  description = "CIDR of the existing VPC, used to scope DNS egress"
  type        = string
  default     = ""
}

variable "container_image" {
  description = "Public image URI built from the HYBRIDOPS portfolio pipeline"
  type        = string
  default     = ""
}

resource "aws_security_group" "overflow" {
  count       = var.enable_aws_provisioning ? 1 : 0
  name        = "hybridops-overflow"
  description = "Restricted HTTP ingress for HYBRIDOPS demonstration"
  vpc_id      = var.vpc_id

  lifecycle {
    precondition {
      condition     = var.aws_action_approval == "APPROVE-HYBRIDOPS-AWS-PROVISIONING"
      error_message = "Provisioning is guarded. Use scripts/Invoke-HYBRIDOPS-Terraform.ps1 after reviewing and explicitly approving the action."
    }
    precondition {
      condition     = length(var.vpc_id) > 0 && length(var.app_cidr) > 0 && length(var.vpc_cidr) > 0
      error_message = "Set a VPC ID, VPC CIDR, and your public IPv4 /32 ingress address before provisioning."
    }
  }

  ingress {
    description = "HTTP from the trusted demo ingress only"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = [var.app_cidr]
  }

  egress {
    description = "DNS to the existing VPC resolver"
    from_port   = 53
    to_port     = 53
    protocol    = "udp"
    cidr_blocks = [var.vpc_cidr]
  }

  egress {
    description = "DNS to the existing VPC resolver"
    from_port   = 53
    to_port     = 53
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }

  egress {
    description = "HTTPS to package repositories and the public container registry"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "HTTP to package mirrors that do not offer HTTPS"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Project = "INT378-HYBRIDOPS"
  }
}

resource "aws_instance" "overflow" {
  count                       = var.enable_aws_provisioning ? 1 : 0
  ami                         = var.ami_id
  instance_type               = var.instance_type
  subnet_id                   = var.subnet_id
  vpc_security_group_ids      = [aws_security_group.overflow[0].id]
  associate_public_ip_address = true
  user_data_replace_on_change = true

  user_data = <<-USERDATA
    #!/bin/bash
    set -euo pipefail
    dnf update -y
    dnf install -y docker
    systemctl enable --now docker
    docker pull ${var.container_image}
    docker run -d --restart unless-stopped --name hybridops-portfolio \\
      --health-cmd='wget -q -O /dev/null http://127.0.0.1/ || exit 1' \\
      --health-interval=10s --health-timeout=3s --health-retries=12 --health-start-period=15s \\
      -p 80:80 ${var.container_image}
    for attempt in $(seq 1 30); do
      state=$(docker inspect --format '{{.State.Health.Status}}' hybridops-portfolio)
      if [ "$state" = healthy ]; then exit 0; fi
      if [ "$state" = unhealthy ]; then break; fi
      sleep 5
    done
    echo "HYBRIDOPS application health check failed" >&2
    exit 1
  USERDATA

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    encrypted             = true
    volume_type           = "gp3"
    volume_size           = 8
    delete_on_termination = true
  }

  lifecycle {
    precondition {
      condition     = length(var.subnet_id) > 0 && length(var.ami_id) > 0 && length(var.container_image) > 0
      error_message = "Set a subnet, AMI, and container image before provisioning."
    }
  }

  tags = {
    Name      = "hybridops-overflow"
    Project   = "INT378-HYBRIDOPS"
    ManagedBy = "Terraform"
  }
}

output "overflow_instance_id" {
  value = try(aws_instance.overflow[0].id, null)
}

output "overflow_public_ip" {
  value = try(aws_instance.overflow[0].public_ip, null)
}

output "overflow_app_url" {
  value = try("http://${aws_instance.overflow[0].public_ip}", null)
}
