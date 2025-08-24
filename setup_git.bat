@echo off
echo 🚀 AI Multi-Agent Inventory Optimization - GitHub Setup
echo ========================================================

REM Change to project directory
cd /d "D:\Hackathons\Accenture\AI-MultiAgent-Inventory-Optimization"
echo 📁 Current directory: %CD%

REM Remove any existing git
if exist ".git" (
    echo 🗑️ Removing existing .git directory...
    rmdir /s /q ".git"
)

REM Initialize git
echo 📁 Initializing Git repository...
git init

REM Configure git
echo ⚙️ Configuring Git...
git config user.name "AI-Inventory-System"
git config user.email "ai-inventory@example.com"

REM Add all files
echo 📦 Adding all files...
git add .

REM Check status
echo 📊 Checking status...
git status

REM Create initial commit
echo 💾 Creating initial commit...
git commit -m "🚀 Initial commit: AI Multi-Agent Inventory Optimization System - Complete award-winning solution with multi-agent architecture, ML models, and novel optimization features"

REM Create main branch
echo 🌿 Creating main branch...
git branch -M main

echo ✅ Git repository setup complete!
echo 📋 Next steps:
echo    1. Create repository on GitHub
echo    2. Add remote: git remote add origin <your-repo-url>
echo    3. Push: git push -u origin main

pause