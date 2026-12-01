# CloudFormation alternative

This template is an alternative to Terraform for the same small AWS deployment. It needs an existing VPC and public subnet. It creates one EC2 host, CodeBuild, ECR, report storage, IAM roles and CloudWatch log groups. Review costs and create an AWS Budget first.

Create the stack from the AWS console or CLI, supplying the existing VPC/subnet and a small EC2 type. Save the stack outputs for Jenkins: `EcrRepositoryUri`, `CodeBuildProjectName`, `ReportsBucket`, and `InstanceId`.

Before deleting the stack, remove only the generated report objects and images in this stack's dedicated resources:

```sh
aws s3 rm "s3://<ReportsBucket output>/reports/" --recursive
aws ecr list-images --repository-name hybridops-apps --query imageIds --output json > image-ids.json
aws ecr batch-delete-image --repository-name hybridops-apps --image-ids file://image-ids.json
aws cloudformation delete-stack --stack-name <your-stack-name>
aws cloudformation wait stack-delete-complete --stack-name <your-stack-name>
```

The ECR repository name is a stack output. If it differs from the example, use that output. These commands target the stack-created bucket and repository; keep the stack until deletion is confirmed.
