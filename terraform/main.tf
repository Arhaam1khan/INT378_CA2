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
  region = var.aws_region
}

data "aws_partition" "current" {}

resource "aws_ecr_repository" "application" {
  name                 = "hybridops-apps"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true

  image_scanning_configuration { scan_on_push = true }
  encryption_configuration { encryption_type = "AES256" }
  tags = { Project = "HYBRIDOPS", ManagedBy = "Terraform" }
}

resource "aws_ecr_lifecycle_policy" "application" {
  repository = aws_ecr_repository.application.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep ten recent images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 10
      }
      action = { type = "expire" }
    }]
  })
}

resource "aws_s3_bucket" "reports" {
  bucket_prefix = "hybridops-reports-"
  force_destroy = true
  tags          = { Project = "HYBRIDOPS", ManagedBy = "Terraform" }
}

resource "aws_s3_bucket_public_access_block" "reports" {
  bucket                  = aws_s3_bucket.reports.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "reports" {
  bucket = aws_s3_bucket.reports.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "reports" {
  bucket = aws_s3_bucket.reports.id
  rule {
    id     = "expire-build-reports"
    status = "Enabled"
    expiration { days = 30 }
  }
}

resource "aws_cloudwatch_log_group" "build" {
  name              = "/aws/codebuild/hybridops-app-build"
  retention_in_days = 14
  tags              = { Project = "HYBRIDOPS" }
}

resource "aws_cloudwatch_log_group" "application" {
  name              = "/hybridops/application"
  retention_in_days = 14
  tags              = { Project = "HYBRIDOPS" }
}

resource "aws_cloudwatch_log_group" "deployments" {
  name              = "/hybridops/deployments"
  retention_in_days = 14
  tags              = { Project = "HYBRIDOPS" }
}

resource "aws_iam_role" "codebuild" {
  name = "hybridops-codebuild"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "codebuild.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "codebuild" {
  name = "build-ecr-and-reports"
  role = aws_iam_role.codebuild.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.build.arn}:*"
      },
      { Effect = "Allow", Action = ["ecr:GetAuthorizationToken"], Resource = "*" },
      {
        Effect = "Allow"
        Action = [
          "ecr:BatchCheckLayerAvailability", "ecr:CompleteLayerUpload", "ecr:InitiateLayerUpload",
          "ecr:PutImage", "ecr:UploadLayerPart"
        ]
        Resource = aws_ecr_repository.application.arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetBucketAcl", "s3:GetBucketLocation"]
        Resource = aws_s3_bucket.reports.arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:AbortMultipartUpload"]
        Resource = "${aws_s3_bucket.reports.arn}/*"
      }
    ]
  })
}

resource "aws_codebuild_project" "application" {
  name           = "hybridops-app-build"
  description    = "Isolated build and security scans for public GitHub repositories"
  service_role   = aws_iam_role.codebuild.arn
  build_timeout  = 45
  queued_timeout = 60

  artifacts {
    type                   = "S3"
    location               = aws_s3_bucket.reports.id
    path                   = "reports"
    name                   = "build-reports"
    packaging              = "ZIP"
    override_artifact_name = true
  }
  source {
    type      = "NO_SOURCE"
    buildspec = file("${path.module}/../build/buildspec.yml")
  }
  environment {
    compute_type                = "BUILD_GENERAL1_SMALL"
    image                       = "aws/codebuild/standard:7.0"
    type                        = "LINUX_CONTAINER"
    image_pull_credentials_type = "CODEBUILD"
    privileged_mode             = true

    environment_variable {
      name  = "ECR_REPOSITORY_URI"
      value = aws_ecr_repository.application.repository_url
    }
    environment_variable {
      name  = "REPORTS_BUCKET"
      value = aws_s3_bucket.reports.id
    }
    environment_variable {
      name  = "AWS_DEFAULT_REGION"
      value = var.aws_region
    }
  }
  logs_config {
    cloudwatch_logs {
      status     = "ENABLED"
      group_name = aws_cloudwatch_log_group.build.name
    }
  }
  tags = { Project = "HYBRIDOPS", ManagedBy = "Terraform" }
}

resource "aws_iam_role" "instance" {
  name = "hybridops-app-instance"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.instance.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "instance" {
  name = "pull-images-and-write-app-logs"
  role = aws_iam_role.instance.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["ecr:GetAuthorizationToken"], Resource = "*" },
      {
        Effect   = "Allow"
        Action   = ["ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"]
        Resource = aws_ecr_repository.application.arn
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = ["${aws_cloudwatch_log_group.application.arn}:*", "${aws_cloudwatch_log_group.deployments.arn}:*"]
      },
      {
        Effect    = "Allow"
        Action    = ["cloudwatch:PutMetricData"]
        Resource  = "*"
        Condition = { StringEquals = { "cloudwatch:namespace" = "HYBRIDOPS/EC2" } }
      }
    ]
  })
}

resource "aws_iam_instance_profile" "application" {
  name = "hybridops-app-instance"
  role = aws_iam_role.instance.name
}

resource "aws_security_group" "application" {
  name_prefix = "hybridops-app-"
  description = "Public HTTP application access; management uses SSM, with no SSH"
  vpc_id      = var.vpc_id
  ingress {
    description = "Public demo application HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Project = "HYBRIDOPS", ManagedBy = "Terraform" }
}

data "aws_ssm_parameter" "al2023" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

resource "aws_instance" "application" {
  ami                         = data.aws_ssm_parameter.al2023.value
  instance_type               = var.instance_type
  subnet_id                   = var.subnet_id
  vpc_security_group_ids      = [aws_security_group.application.id]
  iam_instance_profile        = aws_iam_instance_profile.application.name
  associate_public_ip_address = true
  user_data_replace_on_change = false
  user_data                   = <<-USERDATA
    #!/bin/bash
    set -euo pipefail
    dnf install -y docker amazon-cloudwatch-agent
    systemctl enable --now docker
    cat > /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json <<'JSON'
    {
      "agent": {"metrics_collection_interval": 60},
      "metrics": {
        "namespace": "HYBRIDOPS/EC2",
        "append_dimensions": {"InstanceId": "$${aws:InstanceId}"},
        "metrics_collected": {
          "cpu": {"measurement": ["cpu_usage_idle", "cpu_usage_user", "cpu_usage_system"]},
          "mem": {"measurement": ["mem_used_percent"]},
          "disk": {"measurement": ["used_percent"], "resources": ["/"]},
          "net": {"measurement": ["bytes_sent", "bytes_recv"]}
        }
      },
      "logs": {"logs_collected": {"files": {"collect_list": [
        {"file_path": "/var/log/messages", "log_group_name": "/hybridops/deployments", "log_stream_name": "{instance_id}"}
      ]}}}
    }
    JSON
    /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json -s
    systemctl enable --now amazon-ssm-agent || true
  USERDATA

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    encrypted             = true
    volume_type           = "gp3"
    volume_size           = 12
    delete_on_termination = true
  }
  tags = { Name = "hybridops-app", Project = "HYBRIDOPS", ManagedBy = "Terraform" }
}
