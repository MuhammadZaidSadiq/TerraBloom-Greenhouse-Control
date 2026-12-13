#!/usr/bin/env bash
set -u
echo "== Docker Compose app =="; curl -fsS http://127.0.0.1/api/health; echo
echo "== Kubernetes app =="; curl -fsS http://127.0.0.1:30080/api/health; echo
echo "== Jenkins =="; curl -fsSI http://127.0.0.1:8080 | head -1
echo "== Prometheus targets =="; curl -fsS http://127.0.0.1:9090/api/v1/targets | head -c 500; echo
echo "== Grafana =="; curl -fsS http://127.0.0.1:3000/api/health; echo
echo "== SonarQube =="; curl -fsS http://127.0.0.1:9000/api/system/status; echo
echo "== Kubernetes =="; kubectl get nodes; kubectl get pods -o wide
