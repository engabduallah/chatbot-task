# Start Development Environment Script for Windows PowerShell

param(
    [switch]$Clean = $false
)

Write-Host "🚀 Starting Chatbot Development Environment..." -ForegroundColor Green

# Check if Docker is running
try {
    docker info | Out-Null
} catch {
    Write-Host "❌ Docker is not running. Please start Docker and try again." -ForegroundColor Red
    exit 1
}

# Check if .env.local exists
if (!(Test-Path ".env.local")) {
    Write-Host "📋 Creating .env.local from template..." -ForegroundColor Yellow
    Copy-Item ".env.local.example" ".env.local"
    Write-Host "⚠️  Please edit .env.local with your API keys before continuing." -ForegroundColor Yellow
    Write-Host "   Required: OPENWEATHER_API_KEY, SEMANTIC_SCHOLAR_API_KEY" -ForegroundColor Yellow
    Read-Host "Press Enter when ready"
}

# Clean restart if requested
if ($Clean) {
    Write-Host "🧹 Cleaning previous data..." -ForegroundColor Yellow
    docker-compose -f docker-compose.local.yml down -v
}

# Start services
Write-Host "🐳 Starting Docker services..." -ForegroundColor Blue
docker-compose -f docker-compose.local.yml up -d

# Wait for services to be healthy
Write-Host "⏳ Waiting for services to start..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Check service health
Write-Host "🔍 Checking service status..." -ForegroundColor Blue
docker-compose -f docker-compose.local.yml ps

# Wait for Ollama to download model
Write-Host "🤖 Waiting for LLM model to download (this may take a few minutes on first run)..." -ForegroundColor Yellow
$timeout = 300
$elapsed = 0
do {
    Start-Sleep -Seconds 5
    $elapsed += 5
    $logs = docker-compose -f docker-compose.local.yml logs ollama-setup
    if ($logs -match "Model pulled successfully") {
        break
    }
} while ($elapsed -lt $timeout)

if ($elapsed -ge $timeout) {
    Write-Host "⚠️  Model download may still be in progress" -ForegroundColor Yellow
}

# Run database migrations
Write-Host "🗄️  Running database migrations..." -ForegroundColor Blue
try {
    docker-compose -f docker-compose.local.yml exec -T chatbot alembic upgrade head
} catch {
    Write-Host "⚠️  Migration may have failed - check logs" -ForegroundColor Yellow
}

# Final health check
Write-Host "🏥 Performing health check..." -ForegroundColor Blue
Start-Sleep -Seconds 5

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 10
    if ($response.StatusCode -eq 200) {
        Write-Host "✅ All services are running!" -ForegroundColor Green
        Write-Host ""
        Write-Host "🌐 Access your application:" -ForegroundColor Cyan
        Write-Host "   - Web UI: http://localhost:8000" -ForegroundColor White
        Write-Host "   - API Docs: http://localhost:8000/api/v1/api-docs" -ForegroundColor White
        Write-Host "   - Health Check: http://localhost:8000/health" -ForegroundColor White
        Write-Host ""
        Write-Host "📊 Service Ports:" -ForegroundColor Cyan
        Write-Host "   - Chatbot API: 8000" -ForegroundColor White
        Write-Host "   - PostgreSQL: 5432" -ForegroundColor White
        Write-Host "   - Redis: 6379" -ForegroundColor White
        Write-Host "   - Ollama: 11434" -ForegroundColor White
    }
} catch {
    Write-Host "⚠️  Health check failed. Check logs with:" -ForegroundColor Yellow
    Write-Host "   docker-compose -f docker-compose.local.yml logs chatbot" -ForegroundColor White
}

Write-Host ""
Write-Host "🛠️  Useful commands:" -ForegroundColor Cyan
Write-Host "   View logs: docker-compose -f docker-compose.local.yml logs -f" -ForegroundColor White
Write-Host "   Stop services: .\scripts\stop-dev.ps1" -ForegroundColor White
Write-Host "   Restart: docker-compose -f docker-compose.local.yml restart chatbot" -ForegroundColor White
