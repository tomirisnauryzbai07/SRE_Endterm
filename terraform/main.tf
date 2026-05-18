provider "aws" {
  region = var.aws_region
}

locals {
  common_tags = {
    Project = var.project_name
    Owner   = "SRE"
  }
}

resource "aws_security_group" "sre_project" {
  name        = "${var.project_name}-sg"
  description = "Security group for SRE end-term project"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 3000
    to_port     = 3000
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 9090
    to_port     = 9090
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 5000
    to_port     = 5006
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = local.common_tags
}

resource "aws_key_pair" "deployer" {
  key_name   = var.key_name
  public_key = file(var.public_key_path)

  tags = local.common_tags
}

resource "aws_instance" "swarm_manager" {
  ami                    = var.ami_id
  instance_type          = var.instance_type
  key_name               = aws_key_pair.deployer.key_name
  vpc_security_group_ids = [aws_security_group.sre_project.id]

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-swarm-manager"
    Role = "swarm-manager"
  })
}

resource "aws_instance" "k8s_master" {
  ami                    = var.ami_id
  instance_type          = var.instance_type
  key_name               = aws_key_pair.deployer.key_name
  vpc_security_group_ids = [aws_security_group.sre_project.id]

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-k8s-master"
    Role = "k8s-master"
  })
}

resource "local_file" "ansible_inventory" {
  filename = "${path.module}/generated_inventory.ini"
  content  = templatefile("${path.module}/inventory.tmpl", {
    swarm_manager_ip = aws_instance.swarm_manager.public_ip
    k8s_master_ip    = aws_instance.k8s_master.public_ip
  })
}
