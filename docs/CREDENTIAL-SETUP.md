# HYBRIDOPS Credential Setup

HYBRIDOPS starts in local simulation mode without AWS, GitHub, or Docker Hub credentials. Do not paste credentials into Codex, source files, `.env.example`, Terraform variables, container build arguments, or reports. Never use AWS root credentials. The repository's Jenkinsfile uses Jenkins Credentials for integrations that need authentication; local Grafana uses a generated password.

## 1. Local Grafana administrator password

1. Open PowerShell in the `HYBRIDOPS-Project` directory.
2. Run `./scripts/Initialize-HYBRIDOPS-Environment.ps1`.
3. This copies `.env.example` to an ignored `.env` and generates a 48-byte cryptographically random password. It does not print the password and does not replace an existing `.env`.
4. Start the local monitoring stack with `docker compose -f docker-compose.windows.yml --env-file .env up -d` on Windows, or use the Linux compose file on Linux.
5. To view or rotate it, open `.env` locally. To rotate an already initialized Grafana instance, update the password and follow Grafana's supported admin-password reset process; changing the environment value alone does not necessarily change the password stored in Grafana's data volume.

No external account or cloud permission is needed. Access is local to the demo host by default. To revoke the credential, rotate it in Grafana and update `.env`; remove the local `.env` only after it is no longer needed. `.env` is ignored by Git.

## 2. Jenkins credential store

In Jenkins, open **Manage Jenkins > Credentials > System > Global credentials > Add Credentials**. Use a restricted Jenkins folder/store where available. Store each integration separately with the IDs below. Do not put tokens in job parameters, Jenkinsfile text, shell command arguments, or build logs. Credential bindings are only invoked when the relevant optional pipeline stage is enabled.

### GitHub checkout token (optional)

1. Create a GitHub fine-grained personal access token limited to the one repository Jenkins must clone. Public repository checkout works without a token.
2. Grant **Contents: Read-only** (and repository metadata read access where GitHub requires it). Do not grant write, workflow, administration, or organization permissions for this checkout pipeline.
3. In Jenkins add a **Username with password** credential with ID `github-token`; use the GitHub account name as username and the token as password.
4. For a build, enable **USE_GITHUB_CREDENTIALS**. Leave it disabled for anonymous public checkout.
5. To revoke access, delete/disable the Jenkins credential and revoke the token in GitHub's token settings. Revoke it immediately if exposed.

### Docker Hub publishing token (optional)

1. Create a Docker Hub access token for the account or robot that owns the target image repository.
2. Grant repository push/pull rights only for that repository; do not use an account password or an organization-wide administrator token.
3. Add a Jenkins **Username with password** credential with ID `dockerhub-creds`; use the Docker Hub username/robot name and access token.
4. Set `REGISTRY_IMAGE` to `docker.io/<namespace>/<repository>` and enable **PUBLISH_IMAGE**. Publishing is disabled by default. The pipeline logs in through standard input and logs out after pushing.
5. To revoke, remove the Jenkins credential and revoke the access token in Docker Hub. Also remove any image tags that should no longer be available.

### Application runtime secret (optional)

The supplied portfolio is a static site and currently has no application secret requirement. If a later app explicitly needs a runtime secret file:

1. Create the secret in the application's approved secret manager and export it to a protected file through the operator's secure process. Do not commit that file.
2. Add it in Jenkins as a **Secret file** credential with ID `application-secret-file`.
3. The pipeline binds it only during deployment and mounts it read-only at `/run/secrets/application-secret`; it is not copied into the app checkout or image and is not put in Compose. Enable **USE_APPLICATION_SECRET** only when the deployed application is configured to read that path.
4. Restrict Jenkins credential read access to the deployment job/team. Rotate the secret at its issuing system, replace the Jenkins credential, and redeploy to revoke the old value.

Jenkins deletes its temporary credential binding after the block. The deployment agent and Docker daemon are trusted components and must be access-controlled; users with Docker daemon access can inspect running mounts. Never put application secrets in Terraform user data, image layers, GitHub, or Docker Compose.

## 3. AWS local Terraform access (optional, disabled by default)

Local simulation, unit tests, and monitoring do not need AWS credentials. Terraform's `enable_aws_provisioning` defaults to `false`, producing no AWS resources. Never use root credentials and do not rely on an implicit `default` profile.

1. Ask the AWS account administrator to provision a named IAM Identity Center permission set/profile for this demonstration, or a short-lived role session. Require MFA and an expiration. Do not create long-lived IAM user access keys for routine use.
2. For Identity Center, configure a named profile with `aws configure sso --profile hybridops-demo`, then authenticate with `aws sso login --profile hybridops-demo`. For temporary credentials, configure the named profile using the approved AWS credential process/role session. Do not paste values into Terraform files or chat.
3. Confirm the intended identity without printing keys: `aws sts get-caller-identity --profile hybridops-demo`. The wrapper repeats this identity check and refuses an AWS root identity.
4. Initialize and validate using the wrapper below. For a plan, the wrapper requires a valid named profile, confirms identity and region, and explicitly enables the resource definitions for a read-only Terraform plan. `terraform plan` does not create billable resources; review its proposed changes and cost.
5. Before a real apply, review the complete plan, account, region, CIDR, AMI, image, budget, and expected charges. Then use the wrapper and type the exact approval phrase when prompted; Terraform asks for a final apply confirmation as well. Destroy has a separate approval phrase. Do not run `terraform apply` or `terraform destroy` directly.

For the temporary classroom session described here, the operator uses temporary PowerUserAccess credentials in the explicitly named profile. Keep the session short-lived and use MFA. This simplified Terraform template calls EC2 and security-group APIs only: it needs instance and security-group create/describe/update/terminate/delete actions, tagging, and read-only discovery for the chosen VPC, subnet, and AMI. It creates no IAM role, instance profile, or policy and does not need `iam:PassRole`. The EC2 instance receives no AWS permissions. The Terraform wrapper restricts this deployment to `ap-south-1` and `/32` public IPv4 ingress. Do not use root credentials.

Before planning, copy `terraform/terraform.tfvars.example` to ignored `terraform/terraform.tfvars` and replace every placeholder. Set `app_cidr` to your current public IPv4 address with exactly `/32`; broad ranges are rejected. Set `container_image` to the publicly accessible immutable Docker Hub tag for the HYBRIDOPS portfolio. Select a public subnet, VPC, and AMI in `ap-south-1`. These values are configuration, not credentials; never put tokens or passwords in the variable file.

```powershell
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action init -AwsProfile hybridops-demo
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action validate -AwsProfile hybridops-demo
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action plan -AwsProfile hybridops-demo
# Only after plan review, approved budget and explicit operator decision:
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action apply -AwsProfile hybridops-demo
# After the demo, review resources and then explicitly approve cleanup:
./scripts/Invoke-HYBRIDOPS-Terraform.ps1 -Action destroy -AwsProfile hybridops-demo
```

Terraform defaults to zero resources. The plan wrapper enables resource definitions only to calculate a proposed plan and checks the explicitly named AWS identity; it does not apply. The template manages only the EC2 instance, its security group, and its encrypted root disk. The apply wrapper requires typed operator approval and Terraform's final confirmation. Destroy has a separate typed approval. Keep state and plan files private and use an encrypted, access-controlled remote backend with locking for team use. State can contain sensitive infrastructure values even when outputs are not secrets.

To revoke AWS access, end the SSO/role session, remove the local named profile and cached SSO session, and ask the administrator to revoke the temporary PowerUserAccess session/assignment. Rotate or revoke any temporary access keys at their issuer. Run the separately approved destroy operation if HYBRIDOPS Terraform resources remain, then verify the EC2 instance, security group, and attached EBS volume are gone. Check separately for manually created project resources.

## 4. Credential presence checks

Run `./scripts/Test-HYBRIDOPS-CredentialPresence.ps1` to see whether local Grafana initialization is present. It reports status only. Jenkins checks a credential when its `withCredentials` binding is entered; a missing ID fails that optional stage without printing the value. AWS is deliberately not queried by the local presence script. Use the explicit profile and `aws sts get-caller-identity` command above when preparing an approved AWS session.

## 5. Local simulation

Create the local Grafana password, then start the monitoring stack. The scaling controller remains simulation-only. Keep `PUBLISH_IMAGE`, `USE_GITHUB_CREDENTIALS`, and `USE_APPLICATION_SECRET` disabled unless those integrations are required. No AWS profile is needed and Terraform provisioning remains off by default.
