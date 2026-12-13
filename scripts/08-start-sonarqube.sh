#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../security"
echo "vm.max_map_count=262144" | sudo tee /etc/sysctl.d/99-sonarqube.conf >/dev/null
sudo sysctl -w vm.max_map_count=262144
if [ ! -f .env ]; then
  echo "SONAR_DB_PASSWORD=$(openssl rand -hex 24)" > .env
  chmod 600 .env
fi
docker compose -f docker-compose.sonarqube.yml up -d
docker compose -f docker-compose.sonarqube.yml ps
echo "SonarQube: http://<EC2_PUBLIC_IP>:9000"
