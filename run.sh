#!/bin/bash

# AI Multi-Agent Inventory Optimization System
# Quick start script

set -e

echo "🤖 AI Multi-Agent Inventory Optimization System"
echo "================================================"

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "🔍 Checking prerequisites..."

if ! command_exists python3; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

if ! command_exists pip; then
    echo "❌ pip is required but not installed."
    exit 1
fi

echo "✅ Prerequisites check passed"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📚 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Check if data files exist
echo "📊 Checking data files..."
if [ ! -f "data/demand_forecasting.csv" ] || [ ! -f "data/inventory_monitoring.csv" ] || [ ! -f "data/pricing_optimization.csv" ]; then
    echo "⚠️ Some data files are missing. Please ensure all CSV files are in the 'data' directory."
fi

# Start the application
echo "🚀 Starting the application..."

# Check if Docker is available and user wants to use it
if command_exists docker && command_exists docker-compose; then
    echo "🐳 Docker detected. Would you like to use Docker? (y/n)"
    read -r use_docker
    
    if [ "$use_docker" = "y" ] || [ "$use_docker" = "Y" ]; then
        echo "🐳 Starting with Docker..."
        docker-compose up -d
        
        echo "⏳ Waiting for services to start..."
        sleep 10
        
        echo "✅ Services started successfully!"
        echo ""
        echo "🌐 Access points:"
        echo "  📊 API Documentation: http://localhost:8000/docs"
        echo "  📈 Dashboard: http://localhost:8501"
        echo "  📊 Grafana: http://localhost:3000 (admin/admin)"
        echo "  🔍 Prometheus: http://localhost:9090"
        echo ""
        echo "📝 To stop services: docker-compose down"
        exit 0
    fi
fi

# Start manually
echo "🔧 Starting services manually..."

# Start API in background
echo "🌐 Starting API server..."
python main.py &
API_PID=$!

# Wait a moment for API to start
sleep 5

# Start dashboard
echo "📈 Starting dashboard..."
streamlit run src/dashboard/app.py &
DASHBOARD_PID=$!

echo ""
echo "✅ Services started successfully!"
echo ""
echo "🌐 Access points:"
echo "  📊 API Documentation: http://localhost:8000/docs"
echo "  📈 Dashboard: http://localhost:8501"
echo ""
echo "📝 To stop services, press Ctrl+C"
echo ""

# Wait for user interrupt
trap 'echo "🛑 Stopping services..."; kill $API_PID $DASHBOARD_PID 2>/dev/null; exit 0' INT

# Keep script running
wait