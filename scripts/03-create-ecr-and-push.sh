#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
REGION=${AWS_REGION:-ap-southeast-2}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGISTRY="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"
for repo in terrabloom-backend terrabloom-frontend; do
  aws ecr describe-repositories --region "$REGION" --repository-names "$repo" >/dev/null 2>&1 || \
  aws ecr create-repository --region "$REGION" --repository-name "$repo" \
    --image-scanning-configuration scanOnPush=true \
    --encryption-configuration encryptionType=AES256 >/dev/null
done
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$REGISTRY"
docker build -t "$REGISTRY/terrabloom-backend:latest" ./backend
docker build -t "$REGISTRY/terrabloom-frontend:latest" ./frontend
docker push "$REGISTRY/terrabloom-backend:latest"
docker push "$REGISTRY/terrabloom-frontend:latest"
aws ecr describe-images --region "$REGION" --repository-name terrabloom-backend --query 'imageDetails[].imageTags' --output table
aws ecr describe-images --region "$REGION" --repository-name terrabloom-frontend --query 'imageDetails[].imageTags' --output table
echo "ECR_REGISTRY=$REGISTRY"
