#!/bin/bash
# Start Development Environment Script

set -e

echo "🚀 Starting Chatbot Development Environment..."

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if .env.local exists
if [ ! -f ".env.local" ]; then
    echo "📋 Creating .env.local from template..."
    cp .env.local.example .env.local
    echo "⚠️  Please edit .env.local with your API keys before continuing."
    echo "   Required: OPENWEATHER_API_KEY, SEMANTIC_SCHOLAR_API_KEY"
    read -p "Press Enter when ready..."
fi

# Start services
echo "🐳 Starting Docker services..."
docker-compose -f docker-compose.local.yml up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to start..."
sleep 10

# Check service health
echo "🔍 Checking service status..."
docker-compose -f docker-compose.local.yml ps

# Wait for Ollama to download model
echo "🤖 Waiting for LLM model to download (this may take a few minutes on first run)..."
timeout 300 bash -c 'until docker-compose -f docker-compose.local.yml logs ollama-setup | grep -q "Model pulled successfully"; do sleep 5; done' || echo "⚠️  Model download may still be in progress"

# Run database migrations
echo "🗄️  Running database migrations..."
docker-compose -f docker-compose.local.yml exec -T chatbot alembic upgrade head || echo "⚠️  Migration may have failed - check logs"

# Final health check
echo "🏥 Performing health check..."
sleep 5
if curl -f http://localhost:8000/health >/dev/null 2>&1; then
    echo "✅ All services are running!"
    echo ""
    echo "🌐 Access your application:"
    echo "   - Web UI: http://localhost:8000"
    echo "   - API Docs: http://localhost:8000/api/v1/api-docs"
    echo "   - Health Check: http://localhost:8000/health"
    echo ""
    echo "📊 Service Ports:"
    echo "   - Chatbot API: 8000"
    echo "   - PostgreSQL: 5432"
    echo "   - Redis: 6379"
    echo "   - Ollama: 11434"
else
    echo "⚠️  Health check failed. Check logs with:"
    echo "   docker-compose -f docker-compose.local.yml logs chatbot"
fi

echo ""
echo "🛠️  Useful commands:"
echo "   View logs: docker-compose -f docker-compose.local.yml logs -f"
echo "   Stop services: docker-compose -f docker-compose.local.yml down"
echo "   Restart: docker-compose -f docker-compose.local.yml restart chatbot"
