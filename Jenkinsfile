pipeline {
    agent any
    options { timestamps(); disableConcurrentBuilds() }
    environment {
        AWS_REGION = 'ap-southeast-2'
        BACKEND_REPO = 'terrabloom-backend'
        FRONTEND_REPO = 'terrabloom-frontend'
    }
    stages {
        stage('Checkout') { steps { checkout scm } }
        stage('Backend Tests') {
            steps {
                sh '''
                    docker run --rm -v "$WORKSPACE:/workspace" -w /workspace python:3.12-slim sh -c \
                    "pip install --no-cache-dir -r backend/requirements.txt pytest && pytest -q backend/tests"
                '''
            }
        }
        stage('Build Docker Images') {
            steps {
                sh '''
                    docker build -t terrabloom-backend:$BUILD_NUMBER -t terrabloom-backend:latest ./backend
                    docker build -t terrabloom-frontend:$BUILD_NUMBER -t terrabloom-frontend:latest ./frontend
                '''
            }
        }
        stage('Push Images to ECR') {
            steps {
                sh '''
                    ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
                    REGISTRY="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
                    aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$REGISTRY"
                    for image in backend frontend; do
                      docker tag "terrabloom-$image:$BUILD_NUMBER" "$REGISTRY/terrabloom-$image:$BUILD_NUMBER"
                      docker tag "terrabloom-$image:latest" "$REGISTRY/terrabloom-$image:latest"
                      docker push "$REGISTRY/terrabloom-$image:$BUILD_NUMBER"
                      docker push "$REGISTRY/terrabloom-$image:latest"
                    done
                '''
            }
        }
        stage('Deploy with Docker Compose') {
            steps {
                sh '''
                    test -f /etc/terrabloom.env
                    cp /etc/terrabloom.env .env
                    docker compose -p terrabloom up -d --build --remove-orphans
                '''
            }
        }
        stage('Verify Deployment') {
            steps {
                sh '''
                    for i in $(seq 1 30); do
                      if curl -fsS http://127.0.0.1/api/health; then exit 0; fi
                      sleep 3
                    done
                    docker compose -p terrabloom ps
                    docker compose -p terrabloom logs --tail=100
                    exit 1
                '''
            }
        }
    }
    post { always { sh 'rm -f .env' } }
}
