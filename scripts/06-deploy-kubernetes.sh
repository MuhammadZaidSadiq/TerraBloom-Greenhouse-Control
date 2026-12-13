#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
REGION=${AWS_REGION:-ap-southeast-2}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGISTRY="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"
minikube status >/dev/null 2>&1 || minikube start --driver=docker --cpus=4 --memory=8192 --disk-size=20g
kubectl create secret generic terrabloom-db-secret --from-env-file=/etc/terrabloom.env --dry-run=client -o yaml | kubectl apply -f -
# ECR passwords expire, so refresh this secret every deployment.
kubectl delete secret ecr-registry-secret --ignore-not-found
kubectl create secret docker-registry ecr-registry-secret \
  --docker-server="$REGISTRY" --docker-username=AWS \
  --docker-password="$(aws ecr get-login-password --region "$REGION")"
sed "s|__ECR_REGISTRY__|$REGISTRY|g" k8s/terrabloom.yaml | kubectl apply -f -
kubectl rollout status deployment/terrabloom-db --timeout=300s
kubectl rollout status deployment/terrabloom-backend --timeout=300s
kubectl rollout status deployment/terrabloom-frontend --timeout=300s
pkill -f "kubectl port-forward svc/terrabloom-frontend 30080:80" || true
nohup kubectl port-forward svc/terrabloom-frontend 30080:80 --address=0.0.0.0 > /tmp/terrabloom-port-forward.log 2>&1 &
sleep 5
kubectl get nodes -o wide
kubectl get pods -o wide
curl -fsS http://127.0.0.1:30080/api/health
echo
