# TerraBloom Greenhouse Control

A brand-new three-tier DevOps project for managing smart greenhouse growing zones.

## Architecture

| Tier | Technology | Purpose |
|---|---|---|
| Frontend | Nginx, HTML, CSS, JavaScript | Dashboard for zones, moisture, temperature and watering |
| Backend | Python Flask + Gunicorn | API, health checks, statistics and Prometheus metrics |
| Database | MySQL 8.4 | Stores greenhouse zones |

Local mode uses the same frontend/backend with SQLite, so it can be tested without Docker.

## Features

- Add, search, water and delete growing zones
- Soil-moisture and temperature tracking
- Healthy, Needs Water and Critical status calculation
- Water-need and health-score calculation
- Live dashboard statistics
- `/api/health`, `/api/zones`, `/api/stats` and `/metrics`
- Backend tests and Selenium end-to-end test

## Complete DevOps Coverage

- Git and GitHub
- Docker and Docker Compose
- Amazon ECR with scan-on-push
- Jenkins CI/CD with GitHub webhook
- GitHub Actions CI
- Kubernetes single-node and multi-node with Minikube
- Ansible automation and verification
- Terraform for existing EC2/security group plus ECR/IAM resources
- Selenium browser testing
- Prometheus, Grafana and Node Exporter
- SonarQube code analysis
- Trivy image, filesystem, secret and configuration scanning

## Project Structure

```text
TerraBloom-Greenhouse-Control/
├── .github/workflows/ci.yml
├── frontend/
├── backend/
│   └── tests/
├── database/
├── k8s/
├── ansible/
├── terraform/
├── selenium/
├── monitoring/
├── security/
├── scripts/
├── docker-compose.yml
├── Jenkinsfile
├── sonar-project.properties
├── run_local.py
└── README.md
```

## Stage-by-Stage Runbook

### Stage 1 — Create the new EC2 instance

Use a fresh instance, separate from any previous project:

- Name: `TerraBloom-DevOps-Server`
- AMI: Ubuntu Server 24.04 LTS
- Instance type: `t3.xlarge` recommended because Jenkins, Kubernetes, Grafana and SonarQube will share one server
- Storage: 50 GB gp3
- Key pair: create/download a new key pair and keep the `.pem` private
- Security group: `terrabloom-devops-sg`

Inbound rules:

| Port | Source | Purpose |
|---:|---|---|
| 22 | My IP only | SSH |
| 80 | Anywhere IPv4 | Docker Compose app |
| 3000 | Anywhere IPv4 | Grafana |
| 8080 | Anywhere IPv4 | Jenkins/webhook |
| 9000 | Anywhere IPv4 | SonarQube |
| 9090 | Anywhere IPv4 | Prometheus |
| 30080 | Anywhere IPv4 | Kubernetes app |

Do **not** open MySQL port `3306`. Do **not** set SSH to `0.0.0.0/0`.

Checkpoint: instance is running, status checks pass, and the public IP is noted.

### Stage 2 — Create GitHub repository and upload everything

Create a new public repository, for example:

```text
terrabloom-greenhouse-control-devops
```

Upload the **contents** of this folder to the repository root. Confirm these are visible at root:

```text
.github/
ansible/
backend/
database/
frontend/
k8s/
monitoring/
scripts/
security/
selenium/
terraform/
docker-compose.yml
Jenkinsfile
README.md
sonar-project.properties
```

Important: `.github/workflows/ci.yml` must be inside `.github/workflows/`, not at repository root. Also confirm `.env.example`, `.gitignore` and `.dockerignore` uploaded; GitHub drag-and-drop sometimes skips dotfiles.

Checkpoint: GitHub Actions `TerraBloom CI` starts and passes.

### Stage 3 — Connect to EC2 and clone

Connect with EC2 Instance Connect or SSH, then:

```bash
git clone https://github.com/<GITHUB_USERNAME>/terrabloom-greenhouse-control-devops.git
cd terrabloom-greenhouse-control-devops
chmod +x scripts/*.sh
```

If Git is not installed yet:

```bash
sudo apt-get update && sudo apt-get install -y git
```

### Stage 4 — Install Docker, AWS CLI and deploy the 3-tier app

```bash
./scripts/01-install-base.sh
newgrp docker
./scripts/02-create-env-and-deploy.sh
```

The second script creates private passwords automatically, copies the environment file to `/etc/terrabloom.env` for Jenkins/Kubernetes, builds the images and waits for health.

Checkpoint:

```bash
curl http://127.0.0.1/api/health
docker compose -p terrabloom ps
```

Open `http://<EC2_PUBLIC_IP>`.

### Stage 5 — IAM role and Amazon ECR

In AWS IAM, create role `TerraBloom-EC2-ECR-Role`:

- Trusted entity: EC2
- Policies:
  - `AmazonEC2ContainerRegistryPowerUser`
  - `AmazonEC2ReadOnlyAccess` (for Terraform reads)
  - `IAMReadOnlyAccess` (for Terraform reads)

Attach the role to the EC2 instance, then run:

```bash
./scripts/03-create-ecr-and-push.sh
```

This creates both private ECR repositories with scan-on-push, builds the images and pushes `latest`.

Checkpoint: both repositories show the `latest` image tag.

### Stage 6 — Jenkins CI/CD

```bash
./scripts/04-install-jenkins.sh
```

Open `http://<EC2_PUBLIC_IP>:8080`, unlock Jenkins with the printed initial password, install suggested plugins and create the admin user.

Create Pipeline job `TerraBloom-Pipeline`:

- Definition: Pipeline script from SCM
- SCM: Git
- Repository URL: the new GitHub repository `.git` URL
- Credentials: none if the repository is public
- Branch: `*/main`
- Script Path: `Jenkinsfile`
- Trigger: GitHub hook trigger for GITScm polling

GitHub webhook:

```text
Payload URL: http://<EC2_PUBLIC_IP>:8080/github-webhook/
Content type: application/json
Secret: blank
Event: Just the push event
Active: checked
```

Checkpoint: Jenkins build succeeds through Checkout, Tests, Build, ECR Push, Deploy and Verify.

### Stage 7 — GitHub Actions

No extra setup is needed after the correct upload. Every push to `main` runs tests, validates Compose and builds both Docker images.

Checkpoint: latest `TerraBloom CI` run is green.

### Stage 8 — Kubernetes single-node

```bash
./scripts/05-install-kubernetes-tools.sh
./scripts/06-deploy-kubernetes.sh
```

The deploy script starts Minikube if needed, creates/refreshes secrets, replaces the ECR registry placeholder, applies the manifest, waits for rollouts and starts the port-forward on `30080`.

Checkpoint:

```bash
kubectl get nodes
kubectl get pods -o wide
curl http://127.0.0.1:30080/api/health
```

Open `http://<EC2_PUBLIC_IP>:30080`.

### Stage 9 — Kubernetes multi-node

```bash
minikube node add
kubectl scale deployment/terrabloom-backend --replicas=3
kubectl scale deployment/terrabloom-frontend --replicas=3
kubectl rollout status deployment/terrabloom-backend
kubectl rollout status deployment/terrabloom-frontend
kubectl get nodes -o wide
kubectl get pods -o wide
```

Checkpoint: two Ready nodes and backend/frontend pods distributed across them.

### Stage 10 — Ansible

```bash
sudo apt-get update && sudo apt-get install -y ansible
ansible-playbook -i ansible/inventory.ini ansible/playbook.yml
```

Run it a second time to demonstrate idempotency.

Checkpoint: `failed=0`, both app health assertions pass and both Kubernetes nodes are shown.

### Stage 11 — Terraform

Install Terraform, then create the private variables file from the example:

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
nano terraform/terraform.tfvars
```

Replace the instance ID with the new EC2 instance ID. Because ECR and IAM were created in earlier stages, import them before applying:

```bash
cd terraform
terraform init
terraform import aws_ecr_repository.backend terrabloom-backend
terraform import aws_ecr_repository.frontend terrabloom-frontend
terraform import aws_iam_role.terrabloom_ec2_ecr TerraBloom-EC2-ECR-Role
terraform import aws_iam_role_policy_attachment.ecr_power_user TerraBloom-EC2-ECR-Role/arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser
terraform plan
terraform apply
terraform plan
terraform output
cd ..
```

Checkpoint: final plan says `No changes. Your infrastructure matches the configuration.`

Never commit `terraform.tfstate` or `terraform.tfvars`.

### Stage 12 — Selenium

```bash
sudo apt-get update
sudo apt-get install -y wget gnupg
wget -q -O /tmp/google-chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt-get install -y /tmp/google-chrome.deb
python3 -m venv .venv-selenium
.venv-selenium/bin/pip install -r selenium/requirements.txt
TERRABLOOM_URL=http://127.0.0.1 SELENIUM_SCREENSHOT=selenium-terrabloom.png .venv-selenium/bin/python selenium/test_terrabloom.py
TERRABLOOM_URL=http://127.0.0.1:30080 SELENIUM_SCREENSHOT=selenium-terrabloom-k8s.png .venv-selenium/bin/python selenium/test_terrabloom.py
```

Checkpoint: both runs end with `SELENIUM TEST PASSED` and clean up their test zone.

### Stage 13 — Prometheus and Grafana

```bash
./scripts/07-start-monitoring.sh
```

Open:

- Prometheus: `http://<EC2_PUBLIC_IP>:9090`
- Grafana: `http://<EC2_PUBLIC_IP>:3000`

Grafana username is `admin`. Read the generated password privately on EC2 with `grep GRAFANA_ADMIN_PASSWORD monitoring/.env`; do not paste it into chat or screenshots.

Checkpoint: all four Prometheus targets are `UP` and the TerraBloom dashboard shows data.

### Stage 14 — SonarQube

```bash
./scripts/08-start-sonarqube.sh
```

Open `http://<EC2_PUBLIC_IP>:9000`, sign in with the initial SonarQube admin flow, change the password, create the TerraBloom project/token and run the scanner. Enter the token only through hidden terminal input:

```bash
read -rsp "Paste SonarQube token: " SONAR_TOKEN; echo
docker run --rm --network host -e SONAR_HOST_URL=http://127.0.0.1:9000 -e SONAR_TOKEN="$SONAR_TOKEN" -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli:latest
unset SONAR_TOKEN
```

Checkpoint: scanner prints `ANALYSIS SUCCESSFUL` and the SonarQube quality gate passes.

Never paste Sonar tokens into chat, GitHub, README files or screenshots. Revoke any token that becomes visible.

### Stage 15 — Trivy

```bash
./scripts/09-run-trivy.sh
ls -lh security/reports/
```

Checkpoint: backend, frontend, filesystem and configuration reports exist. Review findings honestly; scanning is not the same as remediation.

### Stage 16 — Final verification

```bash
./scripts/10-verify-all.sh
```

Verify in the browser:

- Docker Compose app: `http://<EC2_PUBLIC_IP>`
- Kubernetes app: `http://<EC2_PUBLIC_IP>:30080`
- Jenkins: `http://<EC2_PUBLIC_IP>:8080`
- Grafana: `http://<EC2_PUBLIC_IP>:3000`
- Prometheus: `http://<EC2_PUBLIC_IP>:9090`
- SonarQube: `http://<EC2_PUBLIC_IP>:9000`
- GitHub Actions: latest run green

## Errors Prevented This Time

- `cryptography` is already in `backend/requirements.txt` for MySQL 8.4 authentication.
- GitHub Actions file is already in `.github/workflows/ci.yml`.
- Jenkins installation uses the current `jenkins.io-2026.key` signing key.
- SonarQube sources all exist in the repository and tests are excluded from sources to avoid double indexing.
- Selenium reads the API object correctly as `{"zones": [...]}` and cleans up its test zone.
- Kubernetes ECR secret is refreshed on every deployment because ECR login passwords expire.
- Kubernetes manifest registry placeholder is replaced automatically by the deploy script.
- Containers run non-root where supported and Kubernetes security contexts are included.
- ECR scan-on-push is enabled from the start.
- Terraform includes the existing IAM role description and avoids default-tag drift.
- SSH is restricted to My IP and MySQL `3306` stays private.
- Passwords/tokens are generated or entered privately and are never committed.

## Local Run

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.venv\Scripts\python.exe run_local.py
```

Open `http://127.0.0.1:5000`.

## Cost and Safety

Stop the EC2 instance when finished to control cost. The public IP and GitHub webhook URL may change after stop/start unless an Elastic IP is attached. If Kubernetes stops responding after a restart, rerun `./scripts/06-deploy-kubernetes.sh` to refresh the ECR secret and port-forward.

## Final Implementation Status

Completed and verified on a single Ubuntu EC2 instance:

- [x] Three-tier application: Nginx frontend, Flask backend, MySQL database
- [x] Git and GitHub repository
- [x] Docker Compose deployment
- [x] Amazon ECR backend and frontend repositories
- [x] Jenkins pipeline with GitHub webhook configuration
- [x] GitHub Actions CI workflow
- [x] Kubernetes single-node deployment
- [x] Kubernetes multi-node deployment with backend and frontend scaled to 3 replicas
- [x] Ansible automation and health verification (`failed=0`)
- [x] Terraform import, state, outputs, and final no-changes plan
- [x] Selenium tests for Docker Compose and Kubernetes deployments
- [x] Prometheus, Grafana, and Node Exporter monitoring with 4 targets UP
- [x] SonarQube analysis (`ANALYSIS SUCCESSFUL`)
- [x] Trivy image, filesystem, and configuration scans

### Trivy Summary

- Backend image: 56 HIGH, 0 CRITICAL
- Frontend image: 75 HIGH, 3 CRITICAL
- Filesystem scan: 1 LOW, 0 HIGH, 0 CRITICAL
- Configuration scan completed; remediation items include updating base images, reviewing Dockerfile non-root users, adding stricter Kubernetes security contexts, and reviewing mutable ECR tags.

### Operational Notes

- Keep `.env` files, Terraform state, Jenkins credentials, Grafana credentials, SonarQube tokens, and EC2 key files private.
- MySQL port `3306` is not exposed publicly.
- Stop the EC2 instance when idle to control cost.
- The public IP and Jenkins webhook URL may change after an EC2 stop/start unless an Elastic IP is attached.

