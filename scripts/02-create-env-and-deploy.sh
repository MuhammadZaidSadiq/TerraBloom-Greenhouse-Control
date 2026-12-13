#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  ROOT_PASS=$(openssl rand -hex 24)
  APP_PASS=$(openssl rand -hex 24)
  cat > .env <<ENV
MYSQL_ROOT_PASSWORD=$ROOT_PASS
DB_NAME=terrabloom
DB_USER=terrabloom
DB_PASSWORD=$APP_PASS
ENV
  chmod 600 .env
  echo "Created private .env"
fi
sudo install -o root -g docker -m 640 .env /etc/terrabloom.env
docker compose -p terrabloom up -d --build
for i in $(seq 1 40); do
  if curl -fsS http://127.0.0.1/api/health; then echo; docker compose -p terrabloom ps; exit 0; fi
  sleep 3
done
docker compose -p terrabloom ps
docker compose -p terrabloom logs --tail=100
exit 1
