@echo off
REM Hospital Queue Management System - Quick Start Script
REM This script starts the Flask application

echo.
echo =========================================================
echo   Hospital Queue Management System - Starting
echo =========================================================
echo.

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Checking Python environment...
python --version

echo.
echo Starting Flask application...
echo.
echo Application will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.

REM Start the Flask app
python app.py

pause
