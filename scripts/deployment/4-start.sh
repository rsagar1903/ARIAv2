#!/bin/bash
# Start the RIG system

set -e

cd docker/

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Copy .env.example to .env and configure it first."
    exit 1
fi

echo "Starting RIG Troubleshooting System..."

# Start containers
docker compose up -d

echo "Waiting for services to be ready..."
sleep 10

echo "✅ System started!"
echo ""
echo "Access the application at: http://localhost:3000"
echo ""
echo "Check status: docker compose ps"
echo "View logs: docker compose logs -f"
echo "Stop system: docker compose down"