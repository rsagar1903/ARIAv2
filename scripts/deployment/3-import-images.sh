#!/bin/bash
# Import Docker images (run this on organization PC)

set -e

echo "Importing Docker images..."

# Check if docker-images directory exists
if [ ! -d "docker-images" ]; then
    echo "❌ Error: docker-images directory not found!"
    echo "Make sure you're in the project root directory."
    exit 1
fi

# Import images
echo "Importing backend..."
docker load -i docker-images/backend.tar

echo "Importing frontend..."
docker load -i docker-images/frontend.tar

echo "Importing postgres..."
docker load -i docker-images/postgres.tar

echo "Importing redis..."
docker load -i docker-images/redis.tar

echo "✅ All images imported successfully!"
docker images | grep rig-