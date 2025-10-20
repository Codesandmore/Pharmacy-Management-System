# Run tests for Pharmacy PMS
Write-Host "Running Pharmacy PMS tests..." -ForegroundColor Green

# Activate virtual environment
$venvPath = "D:/MinorProject/.venv/Scripts/python.exe"

# Run pytest with verbose output
& $venvPath -m pytest tests/ -v --tb=short

if ($LASTEXITCODE -eq 0) {
    Write-Host "All tests passed!" -ForegroundColor Green
} else {
    Write-Host "Some tests failed!" -ForegroundColor Red
    exit 1
}