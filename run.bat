@echo off
title AI Multi-Agent Inventory Optimization System

echo 🤖 AI Multi-Agent Inventory Optimization System
echo ================================================

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is required but not installed.
    pause
    exit /b 1
)

echo ✅ Python check passed

REM Check if virtual environment exists
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📚 Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Check data files
echo 📊 Checking data files...
if not exist "data\demand_forecasting.csv" (
    echo ⚠️ demand_forecasting.csv is missing in data directory
)
if not exist "data\inventory_monitoring.csv" (
    echo ⚠️ inventory_monitoring.csv is missing in data directory
)
if not exist "data\pricing_optimization.csv" (
    echo ⚠️ pricing_optimization.csv is missing in data directory
)

REM Check for Docker
docker --version >nul 2>&1
if %errorlevel% equ 0 (
    echo 🐳 Docker detected. Would you like to use Docker? (y/n^)
    set /p use_docker=
    
    if /i "%use_docker%"=="y" (
        echo 🐳 Starting with Docker...
        docker-compose up -d
        
        echo ⏳ Waiting for services to start...
        timeout /t 10 /nobreak >nul
        
        echo ✅ Services started successfully!
        echo.
        echo 🌐 Access points:
        echo   📊 API Documentation: http://localhost:8000/docs
        echo   📈 Dashboard: http://localhost:8501
        echo   📊 Grafana: http://localhost:3000 (admin/admin^)
        echo   🔍 Prometheus: http://localhost:9090
        echo.
        echo 📝 To stop services: docker-compose down
        pause
        exit /b 0
    )
)

REM Start manually
echo 🔧 Starting services manually...

REM Start API server
echo 🌐 Starting API server...
start "API Server" cmd /k "venv\Scripts\activate.bat && python main.py"

REM Wait for API to start
timeout /t 5 /nobreak >nul

REM Start dashboard
echo 📈 Starting dashboard...
start "Dashboard" cmd /k "venv\Scripts\activate.bat && streamlit run src\dashboard\app.py"

echo.
echo ✅ Services started successfully!
echo.
echo 🌐 Access points:
echo   📊 API Documentation: http://localhost:8000/docs
echo   📈 Dashboard: http://localhost:8501
echo.
echo 📝 Close the command windows to stop services
pause