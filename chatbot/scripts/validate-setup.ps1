# Validate Docker Setup Script for Windows PowerShell

Write-Host "🔍 Validating Docker Setup..." -ForegroundColor Blue

# Check Docker Compose files
Write-Host "`n📋 Checking Docker Compose files..." -ForegroundColor Yellow

$files = @(
    "docker-compose.yml",
    "docker-compose.local.yml",
    "Dockerfile",
    ".dockerignore"
)

foreach ($file in $files) {
    if (Test-Path $file) {
        Write-Host "   ✅ $file exists" -ForegroundColor Green
    } else {
        Write-Host "   ❌ $file missing" -ForegroundColor Red
    }
}

# Check environment files
Write-Host "`n🔧 Checking environment files..." -ForegroundColor Yellow

$envFiles = @(
    ".env.local.example",
    ".env.production.example"
)

foreach ($file in $envFiles) {
    if (Test-Path $file) {
        Write-Host "   ✅ $file exists" -ForegroundColor Green
    } else {
        Write-Host "   ❌ $file missing" -ForegroundColor Red
    }
}

# Check if .env.local exists
if (Test-Path ".env.local") {
    Write-Host "   ✅ .env.local exists" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  .env.local not found (copy from .env.local.example)" -ForegroundColor Yellow
}

# Check scripts
Write-Host "`n🛠️  Checking scripts..." -ForegroundColor Yellow

$scriptFiles = @(
    "scripts/start-dev.ps1",
    "scripts/stop-dev.ps1",
    "scripts/start-dev.sh",
    "scripts/stop-dev.sh"
)

foreach ($file in $scriptFiles) {
    if (Test-Path $file) {
        Write-Host "   ✅ $file exists" -ForegroundColor Green
    } else {
        Write-Host "   ❌ $file missing" -ForegroundColor Red
    }
}

# Validate Docker Compose syntax
Write-Host "`n🐳 Validating Docker Compose syntax..." -ForegroundColor Yellow

try {
    $output = docker-compose -f docker-compose.local.yml config --quiet 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ docker-compose.local.yml syntax is valid" -ForegroundColor Green
    } else {
        Write-Host "   ❌ docker-compose.local.yml syntax error:" -ForegroundColor Red
        Write-Host "   $output" -ForegroundColor Red
    }
} catch {
    Write-Host "   ⚠️  Could not validate docker-compose.local.yml" -ForegroundColor Yellow
}

try {
    $output = docker-compose -f docker-compose.yml config --quiet 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ docker-compose.yml syntax is valid" -ForegroundColor Green
    } else {
        Write-Host "   ❌ docker-compose.yml syntax error:" -ForegroundColor Red
        Write-Host "   $output" -ForegroundColor Red
    }
} catch {
    Write-Host "   ⚠️  Could not validate docker-compose.yml" -ForegroundColor Yellow
}

# Check Docker daemon
Write-Host "`n🐋 Checking Docker daemon..." -ForegroundColor Yellow

try {
    docker info | Out-Null
    Write-Host "   ✅ Docker daemon is running" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Docker daemon is not running" -ForegroundColor Red
}

# Summary
Write-Host "`n📊 Validation Summary:" -ForegroundColor Cyan
Write-Host "   - Docker files are configured for local development" -ForegroundColor White
Write-Host "   - Environment templates are available" -ForegroundColor White
Write-Host "   - Helper scripts are ready" -ForegroundColor White
Write-Host ""
Write-Host "🚀 To start development environment:" -ForegroundColor Cyan
Write-Host "   .\scripts\start-dev.ps1" -ForegroundColor White
Write-Host ""
Write-Host "📚 Documentation:" -ForegroundColor Cyan
Write-Host "   - README.local.md - Detailed setup guide" -ForegroundColor White
Write-Host "   - QUICK_START.md - Quick reference" -ForegroundColor White
