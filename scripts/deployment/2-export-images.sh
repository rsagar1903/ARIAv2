#!/bin/bash
# Export Docker images for offline deployment

set -e

echo "Exporting Docker images..."

# Create export directory
mkdir -p docker-images

# Export images
echo "Exporting backend..."
docker save -o docker-images/backend.tar rig-backend:latest

echo "Exporting frontend..."
docker save -o docker-images/frontend.tar rig-frontend:latest

echo "Exporting postgres..."
docker save -o docker-images/postgres.tar rig-postgres:latest

echo "Exporting redis..."
docker save -o docker-images/redis.tar rig-redis:latest

echo "✅ Images exported to docker-images/"
ls -lh docker-images/