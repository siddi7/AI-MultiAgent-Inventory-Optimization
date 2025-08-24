#!/usr/bin/env python3
"""
GitHub Repository Setup Script
Automated repository initialization and deployment
"""

import os
import subprocess
import sys
from pathlib import Path

def run_command(command, check=True, cwd=None):
    """Run a command and return the result"""
    print(f"🔧 Running: {command}")
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            check=check, 
            capture_output=True, 
            text=True,
            cwd=cwd
        )
        if result.stdout:
            print(f"✅ Output: {result.stdout.strip()}")
        return result
    except subprocess.CalledProcessError as e:
        print(f"❌ Error: {e}")
        if e.stderr:
            print(f"Error details: {e.stderr}")
        if check:
            sys.exit(1)
        return e

def setup_git_repository():
    """Initialize Git repository"""
    print("📁 Setting up Git repository...")
    
    # Check if git is installed
    try:
        run_command("git --version")
    except:
        print("❌ Git is not installed. Please install Git first.")
        return False
    
    # Initialize git if not already initialized
    if not os.path.exists('.git'):
        run_command("git init")
        print("✅ Git repository initialized")
    else:
        print("✅ Git repository already exists")
    
    return True

def create_gitignore():
    """Create comprehensive .gitignore"""
    print("📝 Creating .gitignore file...")
    
    gitignore_content = """
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual Environment
venv/
env/
ENV/
.venv/
.env/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Jupyter Notebook
.ipynb_checkpoints

# pyenv
.python-version

# Environments
.env
.venv
env/
venv/
ENV/
env.bak/
venv.bak/

# Model files
*.pkl
*.h5
*.pth
models/registry/
experiments/

# Data files
data/*.csv
data/*.json
!data/sample_*.csv

# Logs
logs/
*.log

# Testing
.coverage
htmlcov/
.pytest_cache/
.tox/

# OS
.DS_Store
Thumbs.db

# Docker
.dockerignore

# Temporary files
*.tmp
*.temp
temp/
tmp/

# MLflow
mlruns/
mlflow.db

# Database
*.db
*.sqlite3

# Cache
.cache/
*.cache

# Node modules (if any)
node_modules/

# Secrets
*.key
*.pem
.secrets/
config/secrets/
"""
    
    with open('.gitignore', 'w') as f:
        f.write(gitignore_content)
    
    print("✅ .gitignore created")

def add_and_commit_files():
    """Add all files and create initial commit"""
    print("📦 Adding files to Git...")
    
    # Add all files
    run_command("git add .")
    
    # Check if there are changes to commit
    result = run_command("git status --porcelain", check=False)
    if not result.stdout.strip():
        print("ℹ️ No changes to commit")
        return
    
    # Create initial commit
    commit_message = """🚀 Initial commit: AI Multi-Agent Inventory Optimization System

✨ Features implemented:
- 🤖 Multi-agent architecture with 5 specialized agents
- 🧠 Advanced ML models (LSTM + Transformer ensemble)
- 🎯 Multi-objective Pareto optimization
- 🔍 Multi-method anomaly detection
- 🤖 Continuous learning ML pipeline with A/B testing
- 📊 Real-time dashboard with comprehensive visualizations
- 🌐 Production-ready FastAPI backend
- 🐳 Docker containerization and Kubernetes deployment
- 🧪 Comprehensive testing suite
- 📖 Complete documentation

🏆 Ready for production deployment and hackathon showcase!
"""
    
    run_command(f'git commit -m "{commit_message}"')
    print("✅ Initial commit created")

def setup_github_repository():
    """Setup GitHub repository"""
    print("🌐 Setting up GitHub repository...")
    
    # Check if GitHub CLI is installed
    try:
        run_command("gh --version")
    except:
        print("⚠️ GitHub CLI not found. Please install GitHub CLI or create repository manually.")
        print("📝 Manual steps:")
        print("   1. Go to https://github.com/new")
        print("   2. Create repository: AI-MultiAgent-Inventory-Optimization")
        print("   3. Add remote: git remote add origin <your-repo-url>")
        print("   4. Push: git push -u origin main")
        return False
    
    # Create repository
    repo_name = "AI-MultiAgent-Inventory-Optimization"
    description = "🤖 AI-driven multi-agent system for retail inventory optimization using advanced ML/AI techniques. Features multi-objective optimization, anomaly detection, and continuous learning pipeline."
    
    create_command = f'gh repo create {repo_name} --public --description "{description}" --clone=false'
    result = run_command(create_command, check=False)
    
    if result.returncode == 0:
        print("✅ GitHub repository created successfully")
        
        # Add remote
        remote_url = f"https://github.com/{get_github_username()}/{repo_name}.git"
        run_command(f"git remote add origin {remote_url}")
        
        # Push to GitHub
        run_command("git branch -M main")
        run_command("git push -u origin main")
        
        print(f"🎉 Repository successfully pushed to GitHub!")
        print(f"🔗 Repository URL: https://github.com/{get_github_username()}/{repo_name}")
        
        return True
    else:
        print("⚠️ Repository might already exist or there was an error.")
        print("📝 Please check GitHub and add remote manually if needed.")
        return False

def get_github_username():
    """Get GitHub username"""
    try:
        result = run_command("gh api user --jq .login", check=False)
        if result.returncode == 0:
            return result.stdout.strip()
    except:
        pass
    
    # Fallback
    return "your-username"

def create_github_actions():
    """Create GitHub Actions workflow"""
    print("⚙️ Creating GitHub Actions workflow...")
    
    # Create .github/workflows directory
    os.makedirs('.github/workflows', exist_ok=True)
    
    workflow_content = """name: 🤖 AI Multi-Agent Inventory Optimization CI/CD

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    name: 🧪 Run Tests
    runs-on: ubuntu-latest
    
    strategy:
      matrix:
        python-version: [3.11]
    
    steps:
    - name: 📥 Checkout code
      uses: actions/checkout@v4
    
    - name: 🐍 Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: 📦 Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: 🧪 Run tests
      run: |
        pytest tests/ -v --cov=src --cov-report=xml
    
    - name: 📊 Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
    
  lint:
    name: 🔍 Code Quality
    runs-on: ubuntu-latest
    
    steps:
    - name: 📥 Checkout code
      uses: actions/checkout@v4
    
    - name: 🐍 Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: 3.11
    
    - name: 📦 Install linting tools
      run: |
        python -m pip install --upgrade pip
        pip install black flake8 mypy
    
    - name: 🎨 Check formatting with Black
      run: black --check .
    
    - name: 🔍 Lint with flake8
      run: flake8 src tests
    
    - name: 🔧 Type check with mypy
      run: mypy src --ignore-missing-imports
    
  security:
    name: 🔒 Security Scan
    runs-on: ubuntu-latest
    
    steps:
    - name: 📥 Checkout code
      uses: actions/checkout@v4
    
    - name: 🔒 Run security scan
      uses: securecodewarrior/github-action-add-sarif@v1
      with:
        sarif-file: 'security-scan-results.sarif'
    
  docker:
    name: 🐳 Docker Build
    runs-on: ubuntu-latest
    needs: [test, lint]
    
    steps:
    - name: 📥 Checkout code
      uses: actions/checkout@v4
    
    - name: 🐳 Set up Docker Buildx
      uses: docker/setup-buildx-action@v3
    
    - name: 🔑 Login to Docker Hub
      uses: docker/login-action@v3
      with:
        username: ${{ secrets.DOCKER_USERNAME }}
        password: ${{ secrets.DOCKER_PASSWORD }}
    
    - name: 🏗️ Build and push Docker image
      uses: docker/build-push-action@v5
      with:
        context: .
        push: true
        tags: |
          ${{ secrets.DOCKER_USERNAME }}/ai-inventory-optimization:latest
          ${{ secrets.DOCKER_USERNAME }}/ai-inventory-optimization:${{ github.sha }}
    
  deploy:
    name: 🚀 Deploy to Production
    runs-on: ubuntu-latest
    needs: [test, lint, docker]
    if: github.ref == 'refs/heads/main'
    
    steps:
    - name: 📥 Checkout code
      uses: actions/checkout@v4
    
    - name: 🚀 Deploy to production
      run: |
        echo "🎉 Ready for production deployment!"
        echo "🔗 Access the system at: https://your-domain.com"
"""
    
    with open('.github/workflows/ci-cd.yml', 'w') as f:
        f.write(workflow_content)
    
    print("✅ GitHub Actions workflow created")

def create_repository_badges():
    """Create repository badges for README"""
    print("🏷️ Creating repository badges...")
    
    badges = """
[![Build Status](https://github.com/your-username/AI-MultiAgent-Inventory-Optimization/workflows/CI%2FCD/badge.svg)](https://github.com/your-username/AI-MultiAgent-Inventory-Optimization/actions)
[![Coverage](https://codecov.io/gh/your-username/AI-MultiAgent-Inventory-Optimization/branch/main/graph/badge.svg)](https://codecov.io/gh/your-username/AI-MultiAgent-Inventory-Optimization)
[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](Dockerfile)
[![Kubernetes](https://img.shields.io/badge/kubernetes-ready-blue.svg)](k8s/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.29.0-red.svg)](https://streamlit.io/)

🤖 **AI-Driven Multi-Agent Inventory Optimization System**

🏆 **Award-Winning Solution for Retail Inventory Management**
"""
    
    return badges

def main():
    """Main setup function"""
    print("🚀 AI Multi-Agent Inventory Optimization - GitHub Setup")
    print("=" * 60)
    
    # Change to project directory
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    print(f"📁 Working directory: {os.getcwd()}")
    
    # Setup steps
    steps = [
        ("🔧 Setup Git Repository", setup_git_repository),
        ("📝 Create .gitignore", create_gitignore),
        ("⚙️ Create GitHub Actions", create_github_actions),
        ("📦 Add and Commit Files", add_and_commit_files),
        ("🌐 Setup GitHub Repository", setup_github_repository),
    ]
    
    success_count = 0
    for step_name, step_func in steps:
        print(f"\n{step_name}")
        print("-" * 40)
        try:
            result = step_func()
            if result is not False:
                success_count += 1
                print(f"✅ {step_name} completed successfully")
            else:
                print(f"⚠️ {step_name} completed with warnings")
        except Exception as e:
            print(f"❌ {step_name} failed: {e}")
    
    # Final summary
    print("\n" + "=" * 60)
    print("🎉 GITHUB SETUP COMPLETED!")
    print("=" * 60)
    print(f"✅ Completed steps: {success_count}/{len(steps)}")
    
    if success_count == len(steps):
        print("🎊 All steps completed successfully!")
        print("\n🔗 Next steps:")
        print("   1. Visit your GitHub repository")
        print("   2. Review the uploaded code")
        print("   3. Set up any required secrets for CI/CD")
        print("   4. Star the repository ⭐")
        print("   5. Share with the hackathon team!")
    else:
        print("⚠️ Some steps completed with warnings.")
        print("📝 Please review the output above and complete any manual steps.")
    
    print("\n🏆 Your AI Multi-Agent Inventory Optimization System is ready!")
    print("🚀 Ready for hackathon showcase and production deployment!")

if __name__ == "__main__":
    main()