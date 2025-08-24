#!/usr/bin/env python3
"""
Setup script for AI Multi-Agent Inventory Optimization System
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def run_command(command, check=True):
    """Run a shell command"""
    print(f"Running: {command}")
    try:
        result = subprocess.run(command, shell=True, check=check, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        return result
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {e}")
        if e.stderr:
            print(f"Error output: {e.stderr}")
        if check:
            sys.exit(1)
        return e


def setup_environment():
    """Set up the development environment"""
    print("🚀 Setting up AI Multi-Agent Inventory Optimization System...")
    
    # Check Python version
    if sys.version_info < (3, 11):
        print("❌ Python 3.11+ is required")
        sys.exit(1)
    
    print("✅ Python version check passed")
    
    # Create virtual environment if it doesn't exist
    if not os.path.exists("venv"):
        print("📦 Creating virtual environment...")
        run_command(f"{sys.executable} -m venv venv")
    
    # Determine activation script
    if os.name == 'nt':  # Windows
        activate_script = "venv\\Scripts\\activate"
        pip_path = "venv\\Scripts\\pip"
    else:  # Unix/Linux/macOS
        activate_script = "venv/bin/activate"
        pip_path = "venv/bin/pip"
    
    print("📚 Installing dependencies...")
    run_command(f"{pip_path} install --upgrade pip")
    run_command(f"{pip_path} install -r requirements.txt")
    
    # Set up pre-commit hooks
    print("🔧 Setting up pre-commit hooks...")
    run_command(f"{pip_path} install pre-commit")
    run_command("pre-commit install", check=False)
    
    print("✅ Environment setup complete!")
    print(f"\n🎯 To activate the environment, run:")
    if os.name == 'nt':
        print(f"   {activate_script}")
    else:
        print(f"   source {activate_script}")


def setup_database():
    """Set up the database"""
    print("🗄️ Setting up database...")
    
    # Create data directory if it doesn't exist
    os.makedirs("data", exist_ok=True)
    
    # Check if CSV files exist
    csv_files = ["demand_forecasting.csv", "inventory_monitoring.csv", "pricing_optimization.csv"]
    missing_files = []
    
    for file in csv_files:
        if not os.path.exists(f"data/{file}"):
            missing_files.append(file)
    
    if missing_files:
        print(f"⚠️ Missing data files: {', '.join(missing_files)}")
        print("📋 Please ensure the CSV files are in the 'data' directory")
    else:
        print("✅ Data files found")


def run_tests():
    """Run the test suite"""
    print("🧪 Running tests...")
    
    # Check if pytest is installed
    try:
        import pytest
    except ImportError:
        print("📦 Installing pytest...")
        run_command("pip install pytest pytest-asyncio pytest-cov")
    
    # Run tests
    run_command("python -m pytest tests/ -v --tb=short")


def start_services():
    """Start the application services"""
    print("🚀 Starting services...")
    
    # Check if Docker is available
    docker_result = run_command("docker --version", check=False)
    
    if docker_result.returncode == 0:
        print("🐳 Starting with Docker...")
        run_command("docker-compose up -d")
        print("\n🌐 Services are starting up...")
        print("📊 API Documentation: http://localhost:8000/docs")
        print("📈 Dashboard: http://localhost:8501")
        print("📊 Grafana: http://localhost:3000")
    else:
        print("📝 Docker not available. Starting manually...")
        print("💡 You can start the API with: python main.py")
        print("💡 You can start the dashboard with: streamlit run src/dashboard/app.py")


def clean_environment():
    """Clean up the environment"""
    print("🧹 Cleaning up...")
    
    # Stop Docker services if running
    run_command("docker-compose down", check=False)
    
    # Remove Python cache
    run_command("find . -type d -name __pycache__ -exec rm -rf {} +", check=False)
    run_command("find . -name '*.pyc' -delete", check=False)
    
    # Remove test artifacts
    run_command("rm -rf .pytest_cache htmlcov .coverage", check=False)
    
    print("✅ Cleanup complete!")


def show_status():
    """Show system status"""
    print("📊 System Status")
    print("=" * 50)
    
    # Check Python version
    print(f"🐍 Python: {sys.version}")
    
    # Check virtual environment
    venv_exists = os.path.exists("venv")
    print(f"📦 Virtual Environment: {'✅ Ready' if venv_exists else '❌ Not found'}")
    
    # Check data files
    data_files = ["demand_forecasting.csv", "inventory_monitoring.csv", "pricing_optimization.csv"]
    for file in data_files:
        exists = os.path.exists(f"data/{file}")
        print(f"📄 {file}: {'✅ Found' if exists else '❌ Missing'}")
    
    # Check Docker
    docker_result = run_command("docker --version", check=False)
    docker_status = "✅ Available" if docker_result.returncode == 0 else "❌ Not available"
    print(f"🐳 Docker: {docker_status}")
    
    # Check if services are running
    compose_result = run_command("docker-compose ps", check=False)
    if compose_result.returncode == 0 and "Up" in compose_result.stdout:
        print("🚀 Services: ✅ Running")
    else:
        print("🚀 Services: ❌ Not running")


def main():
    """Main setup function"""
    parser = argparse.ArgumentParser(description="AI Multi-Agent Inventory Optimization Setup")
    parser.add_argument("command", choices=[
        "setup", "database", "test", "start", "clean", "status"
    ], help="Command to execute")
    
    args = parser.parse_args()
    
    print("🤖 AI Multi-Agent Inventory Optimization System")
    print("=" * 60)
    
    if args.command == "setup":
        setup_environment()
        setup_database()
    elif args.command == "database":
        setup_database()
    elif args.command == "test":
        run_tests()
    elif args.command == "start":
        start_services()
    elif args.command == "clean":
        clean_environment()
    elif args.command == "status":
        show_status()
    
    print("\n🎉 Operation completed!")


if __name__ == "__main__":
    main()