#!/bin/bash
# Start development environment

set -e

cd ../../docker/

echo "Starting development environment..."
docker compose -f docker-compose.dev.yml up -d

echo "✅ Development environment started!"
echo ""
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:5173"
echo "PostgreSQL: localhost:5432"
echo "Redis: localhost:6379"
echo ""
echo "Logs: docker compose -f docker-compose.dev.yml logs -f"