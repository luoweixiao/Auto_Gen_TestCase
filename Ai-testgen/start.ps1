# AI TestGen Start Script (Windows Version)
# Simplifies service startup process

Write-Host "🚀 AI TestGen Start Script" -ForegroundColor Green
Write-Host "========================" -ForegroundColor Green
Write-Host ""

# Check Python environment
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Error: Python is not installed" -ForegroundColor Red
    exit 1
}

# Check virtual environment
if (-not (Test-Path "venv")) {
    Write-Host "⚠️ Virtual environment not found, creating..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "✅ Virtual environment created successfully" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Cyan
& "venv\Scripts\Activate.ps1"

# Upgrade pip
Write-Host "📦 Upgrading pip..." -ForegroundColor Cyan
pip install --upgrade pip

# Install dependencies (simplified version)
Write-Host "📥 Installing essential dependencies..." -ForegroundColor Cyan
try {
    pip install fastapi uvicorn pydantic pydantic-settings python-dotenv
    Write-Host "✅ Essential dependencies installed successfully" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Warning: Failed to install all dependencies, but continuing..." -ForegroundColor Yellow
}

# Check environment variables file
if (-not (Test-Path ".env")) {
    Write-Host "⚠️ .env file not found, creating..." -ForegroundColor Yellow
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "✅ .env file created successfully, please edit this file to configure your API keys" -ForegroundColor Green
    } else {
        # Create default .env file
        $envContent = "# AI Model Configuration
QWEN_API_KEY=
QIANFAN_API_KEY=
QIANFAN_SECRET_KEY=
DOBAO_API_KEY=

# Cost Control
MAX_COST_PER_DAY=100.0
COST_ALERT_THRESHOLD=80.0

# Security Configuration
ENABLE_SANITIZATION=true
ENABLE_AUDIT_LOG=true

# Log Configuration
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_PREFIX=/api/v1"
        $envContent | Out-File ".env" -Encoding UTF8
        Write-Host "✅ .env file created successfully, please edit this file to configure your API keys" -ForegroundColor Green
    }
    
    Write-Host ""
    Write-Host "📝 Configuration Tips:" -ForegroundColor Cyan
    Write-Host "  - QWEN_API_KEY: Tongyi Qianwen API key"
    Write-Host "  - QIANFAN_API_KEY: Baidu Qianfan API key"
    Write-Host "  - DOBAO_API_KEY: Doubao Model API key"
    Write-Host ""
    Write-Host "Press any key to continue startup, or Ctrl+C to exit configuration..." -ForegroundColor Yellow
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    Write-Host ""
}

# Start application
Write-Host "🚀 Starting application..." -ForegroundColor Green
Write-Host ""
Write-Host "Service will start at http://localhost:8000" -ForegroundColor Cyan
Write-Host "API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""

# Start application server
python api\main.py
