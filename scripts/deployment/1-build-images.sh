#!/bin/bash
# Build Docker images for deployment

set -e

echo "Building Docker images..."

cd ../../

# Build backend
echo "Building backend image..."
docker build -t rig-backend:latest -f backend/Dockerfile backend/

# Build frontend
echo "Building frontend image..."
docker build -t rig-frontend:latest -f frontend/Dockerfile frontend/

# Pull PostgreSQL and Redis
echo "Pulling PostgreSQL and Redis..."
docker pull postgres:15-alpine
docker pull redis:7-alpine

# Tag with deployment names
docker tag postgres:15-alpine rig-postgres:latest
docker tag redis:7-alpine rig-redis:latest

echo "✅ All images built successfully!"
docker images | grep rig-