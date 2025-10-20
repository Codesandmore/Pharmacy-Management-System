# Setup database and seed with initial data
Write-Host "Setting up Pharmacy PMS database..." -ForegroundColor Green

# Activate virtual environment
$venvPath = "D:/MinorProject/.venv/Scripts/python.exe"

# Copy .env.example to .env if it doesn't exist
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env file from .env.example" -ForegroundColor Yellow
    Write-Host "Please update .env with your configuration before proceeding" -ForegroundColor Yellow
}

# Initialize database and seed
Write-Host "Initializing database and seeding data..." -ForegroundColor Blue
& $venvPath -m app.db.init_db

if ($LASTEXITCODE -eq 0) {
    Write-Host "Database setup completed successfully!" -ForegroundColor Green
} else {
    Write-Host "Database setup failed!" -ForegroundColor Red
    exit 1
}