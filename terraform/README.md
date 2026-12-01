# AWS infrastructure

Terraform creates the isolated CodeBuild project, its narrow build role, an encrypted ECR repository with a ten-image lifecycle policy, a private build-report bucket, and one small EC2 host with an SSM instance profile. The EC2 security group allows HTTP for the demo application and has no SSH rule. Systems Manager runs deployments. `t3.micro` is the default; AWS charges may apply for EC2, EBS, IPv4, logs, ECR storage and data transfer.

## Provision

Use a named AWS profile with temporary credentials and enough permissions to create the listed resources. This is an operator action; the Jenkins deployment credential is not an infrastructure administrator credential.

```sh
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
# Edit the VPC and public subnet IDs first.
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan -out=tfplan
terraform -chdir=terraform show tfplan
```

Review the AWS account, region, security group, and all planned resources. Configure an AWS Budget before applying. Apply only the reviewed project plan:

```sh
terraform -chdir=terraform apply tfplan
terraform -chdir=terraform output
```

Put the outputs into Jenkins global environment variables: `AWS_DEFAULT_REGION`, `CODEBUILD_PROJECT`, `EC2_INSTANCE_ID`, `REPORTS_BUCKET`, and `ECR_REPOSITORY_URI`. Configure the Jenkins AWS credential to use the policy example in `iam/jenkins-deploy-policy.example.json` after replacing its placeholders. Jenkins must not receive IAM, EC2 create/delete, or account administration permissions.

## Clean up

After the demonstration, review the state and destroy only resources managed by this Terraform state:

```sh
terraform -chdir=terraform plan -destroy
terraform -chdir=terraform destroy
```

Do not delete the state until AWS confirms the project resources are gone. Check AWS Budgets and billing after cleanup. CloudFormation is an alternate template in `cloudformation/infrastructure.yaml`; deploy one IaC implementation, not both.
