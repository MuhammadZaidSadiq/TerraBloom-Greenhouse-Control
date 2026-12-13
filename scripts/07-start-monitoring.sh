#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../monitoring"
if [ ! -f .env ]; then
  echo "GRAFANA_ADMIN_PASSWORD=$(openssl rand -hex 18)" > .env
  chmod 600 .env
  echo "Grafana password saved privately in monitoring/.env"
fi
docker compose up -d
docker compose ps
echo "Prometheus: http://<EC2_PUBLIC_IP>:9090"
echo "Grafana:    http://<EC2_PUBLIC_IP>:3000"
