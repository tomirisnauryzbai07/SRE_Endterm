variable "aws_region" {
  description = "AWS region for the SRE environment"
  type        = string
  default     = "eu-central-1"
}

variable "project_name" {
  description = "Name prefix for all provisioned resources"
  type        = string
  default     = "sre-endterm"
}

variable "ami_id" {
  description = "Ubuntu AMI used for virtual machines"
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.small"
}

variable "key_name" {
  description = "Existing AWS SSH key pair name"
  type        = string
}

variable "public_key_path" {
  description = "Local path to the public SSH key used by operators"
  type        = string
  default     = "~/.ssh/id_rsa.pub"
}
