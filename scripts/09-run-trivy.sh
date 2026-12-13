#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p security/reports
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "$PWD/security/reports:/reports" aquasec/trivy:latest image --severity HIGH,CRITICAL -o /reports/trivy-backend.txt terrabloom-backend:latest || true
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "$PWD/security/reports:/reports" aquasec/trivy:latest image --severity HIGH,CRITICAL -o /reports/trivy-frontend.txt terrabloom-frontend:latest || true
docker run --rm -v "$PWD:/workspace" -w /workspace aquasec/trivy:latest fs --scanners vuln,secret -o security/reports/trivy-filesystem.txt . || true
docker run --rm -v "$PWD:/workspace" -w /workspace aquasec/trivy:latest config -o security/reports/trivy-config.txt . || true
ls -lh security/reports/
