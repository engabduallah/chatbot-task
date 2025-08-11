# Stop Development Environment Script for Windows PowerShell

param(
    [switch]$Clean = $false
)

Write-Host "🛑 Stopping Chatbot Development Environment..." -ForegroundColor Red

# Stop services
Write-Host "🐳 Stopping Docker services..." -ForegroundColor Blue

if ($Clean) {
    Write-Host "🧹 Removing all data..." -ForegroundColor Yellow
    docker-compose -f docker-compose.local.yml down -v
} else {
    docker-compose -f docker-compose.local.yml down
}

Write-Host "✅ Development environment stopped." -ForegroundColor Green
Write-Host ""

if (!$Clean) {
    Write-Host "💡 To remove all data (clean restart):" -ForegroundColor Cyan
    Write-Host "   .\scripts\stop-dev.ps1 -Clean" -ForegroundColor White
}

Write-Host ""
Write-Host "🚀 To start again:" -ForegroundColor Cyan
Write-Host "   .\scripts\start-dev.ps1" -ForegroundColor White
