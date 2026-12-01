#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
terraform -chdir=terraform init
terraform -chdir=terraform plan -destroy -out=../destroy.tfplan
terraform -chdir=terraform show ../destroy.tfplan
read -r -p 'Type DESTROY HYBRIDOPS after reviewing the plan: ' APPROVAL
if [ "$APPROVAL" != 'DESTROY HYBRIDOPS' ]; then
  rm -f "$ROOT/destroy.tfplan"
  echo 'Cleanup cancelled.'
  exit 1
fi
terraform -chdir=terraform apply ../destroy.tfplan
rm -f "$ROOT/destroy.tfplan"
