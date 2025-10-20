# Run the Pharmacy PMS development server
Write-Host "Starting Pharmacy PMS Lite development server..." -ForegroundColor Green

# Set environment variables for better debugging
$env:PYTHONPATH = $pwd.Path
$env:PYTHONUNBUFFERED = "1"  # Ensure output is not buffered

# Check if .env exists
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env file from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
}

# Start the development server
Write-Host "Starting server on http://127.0.0.1:8000" -ForegroundColor Blue
Write-Host "API documentation available at http://127.0.0.1:8000/docs" -ForegroundColor Blue
Write-Host "Web interface available at http://127.0.0.1:8000/web/login" -ForegroundColor Blue
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow

# Use python directly to run the server script (which sets up paths correctly)
python run_server.py