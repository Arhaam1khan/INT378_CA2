output "ecr_repository_url" { value = aws_ecr_repository.application.repository_url }
output "codebuild_project_name" { value = aws_codebuild_project.application.name }
output "reports_bucket" { value = aws_s3_bucket.reports.id }
output "instance_id" { value = aws_instance.application.id }
output "application_url" { value = "http://${aws_instance.application.public_ip}" }
output "aws_region" { value = var.aws_region }
