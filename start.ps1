# Start LearnEasy (Backend + Frontend) in development mode
$ErrorActionPreference = "Stop"

Write-Host "Starting LearnEasy Backend on http://localhost:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot\backend'; python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

Write-Host "Starting LearnEasy Frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot\frontend'; npm run dev"

Write-Host "LearnEasy is launching! Open http://localhost:5173" -ForegroundColor Yellow
