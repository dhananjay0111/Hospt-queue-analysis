# Hospital Queue Management System - PowerShell Startup Script

Write-Host "`n" -ForegroundColor Green
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host "  Hospital Queue Management System - Starting" -ForegroundColor Cyan
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host "`n"

# Change to script directory
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $scriptPath

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Python environment: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python from https://www.python.org/downloads/" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "`nStarting Flask application..." -ForegroundColor Green
Write-Host "`nApplication will be available at: http://localhost:5000" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop the server`n" -ForegroundColor Yellow

# Start the Flask app
python app.py

Read-Host "Press Enter to close"
