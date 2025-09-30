#!/bin/bash
set -e

echo "🚀 Starting ContextOS infrastructure..."
docker-compose up -d

echo ""
echo "✅ Infrastructure ready!"
echo ""
echo "   Qdrant:   http://localhost:6333"
echo "   Postgres: postgresql://contextos:dev_password_change_me@localhost:5432/contextos"
echo "   Redis:    redis://localhost:6379"
echo ""
echo "Run 'docker-compose logs -f' to see logs"
