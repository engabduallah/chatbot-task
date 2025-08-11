#!/bin/bash
# Stop Development Environment Script

set -e

echo "🛑 Stopping Chatbot Development Environment..."

# Stop services
echo "🐳 Stopping Docker services..."
docker-compose -f docker-compose.local.yml down

echo "✅ Development environment stopped."
echo ""
echo "💡 To remove all data (clean restart):"
echo "   docker-compose -f docker-compose.local.yml down -v"
echo ""
echo "🚀 To start again:"
echo "   ./scripts/start-dev.sh"
