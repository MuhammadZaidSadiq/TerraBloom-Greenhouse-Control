terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

variable "aws_region" {
  type    = string
  default = "ap-southeast-2"
}

variable "instance_id" {
  type        = string
  description = "Existing TerraBloom EC2 instance ID"
}

variable "iam_role_name" {
  type    = string
  default = "TerraBloom-EC2-ECR-Role"
}

provider "aws" {
  region = var.aws_region
}

data "aws_instance" "terrabloom" {
  instance_id = var.instance_id
}

data "aws_security_group" "terrabloom" {
  id = tolist(data.aws_instance.terrabloom.vpc_security_group_ids)[0]
}

resource "aws_ecr_repository" "backend" {
  name                 = "terrabloom-backend"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }
}

resource "aws_ecr_repository" "frontend" {
  name                 = "terrabloom-frontend"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }
}

resource "aws_iam_role" "terrabloom_ec2_ecr" {
  name        = var.iam_role_name
  description = "Allows EC2 instances to call AWS services on your behalf."

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "ec2.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "ecr_power_user" {
  role       = aws_iam_role.terrabloom_ec2_ecr.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser"
}

output "instance_id" {
  value = data.aws_instance.terrabloom.id
}

output "instance_public_ip" {
  value = data.aws_instance.terrabloom.public_ip
}

output "instance_private_ip" {
  value = data.aws_instance.terrabloom.private_ip
}

output "security_group_id" {
  value = data.aws_security_group.terrabloom.id
}

output "backend_ecr_repository_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "frontend_ecr_repository_url" {
  value = aws_ecr_repository.frontend.repository_url
}

output "iam_role_arn" {
  value = aws_iam_role.terrabloom_ec2_ecr.arn
}
