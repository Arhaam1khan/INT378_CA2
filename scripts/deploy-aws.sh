#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan -out=../tfplan
terraform -chdir=terraform show ../tfplan
read -r -p 'Type APPLY HYBRIDOPS after reviewing this plan: ' APPROVAL
if [ "$APPROVAL" != 'APPLY HYBRIDOPS' ]; then
  rm -f "$ROOT/tfplan"
  echo 'Provisioning cancelled.'
  exit 1
fi
terraform -chdir=terraform apply ../tfplan
rm -f "$ROOT/tfplan"
terraform -chdir=terraform output
