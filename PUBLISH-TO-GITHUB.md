# Publish HYBRIDOPS to INT378_CA2

The source package is prepared locally. To put it in the existing project repository:

```bash
git clone https://github.com/Arhaam1khan/INT378_CA2.git
cd INT378_CA2
# Copy the contents of the extracted HYBRIDOPS-Project folder into this repository root.
cp -a /path/to/HYBRIDOPS-Project/. .
git status
git add -A
git commit -m "Add HYBRIDOPS hybrid cloud DevSecOps platform"
git push origin main
```

Review `git status` before committing. Do not add `.env`, `terraform.tfvars`, Terraform state, plan files, cloud credentials or registry tokens. The `.gitignore` excludes common local secret/state files.
