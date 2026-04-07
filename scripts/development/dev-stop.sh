#!/bin/bash
# Stop development environment

cd ../../docker/
docker compose -f docker-compose.dev.yml down
echo "✅ Development environment stopped"