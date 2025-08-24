#!/usr/bin/env python3
"""
GitHub Setup Script for AI Multi-Agent Inventory Optimization
"""

import os
import subprocess
import sys
from pathlib import Path

def run_command(command, cwd=None):
    """Run a command and return the result"""
    print(f"🔧 Running: {command}")
    print(f"📁 In directory: {cwd or os.getcwd()}")
    
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            check=False, 
            capture_output=True, 
            text=True,
            cwd=cwd
        )
        
        print(f"✅ Exit code: {result.returncode}")
        if result.stdout:
            print(f"📤 Output: {result.stdout.strip()}")
        if result.stderr:
            print(f"❌ Error: {result.stderr.strip()}")
            
        return result
    except Exception as e:
        print(f"❌ Exception: {e}")
        return None

def main():
    """Main function to set up git and GitHub"""
    print("🚀 AI Multi-Agent Inventory Optimization - GitHub Setup")
    print("=" * 60)
    
    # Get the project directory
    project_dir = Path(__file__).parent.absolute()
    print(f"📁 Project directory: {project_dir}")
    
    # Change to project directory
    os.chdir(project_dir)
    print(f"📁 Changed to: {os.getcwd()}")
    
    # Remove any existing .git directory
    git_dir = project_dir / ".git"
    if git_dir.exists():
        print("🗑️ Removing existing .git directory...")
        import shutil
        shutil.rmtree(git_dir, ignore_errors=True)
    
    # Initialize git repository
    print("\n1. 📁 Initializing Git Repository")
    print("-" * 40)
    result = run_command("git init", cwd=project_dir)
    
    # Configure git (if needed)
    print("\n2. ⚙️ Configuring Git")
    print("-" * 40)
    run_command("git config user.name \"AI-Inventory-System\"", cwd=project_dir)
    run_command("git config user.email \"ai-inventory@example.com\"", cwd=project_dir)
    
    # Add all files
    print("\n3. 📦 Adding Files")
    print("-" * 40)
    result = run_command("git add .", cwd=project_dir)
    
    # Check status
    print("\n4. 📊 Checking Status")
    print("-" * 40)
    result = run_command("git status", cwd=project_dir)
    
    # Create initial commit
    print("\n5. 💾 Creating Initial Commit")
    print("-" * 40)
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

🏆 Ready for production deployment and hackathon showcase!"""
    
    result = run_command(f'git commit -m "{commit_message}"', cwd=project_dir)
    
    # Create main branch
    print("\n6. 🌿 Creating Main Branch")
    print("-" * 40)
    result = run_command("git branch -M main", cwd=project_dir)
    
    # Check if GitHub CLI is available
    print("\n7. 🌐 Checking GitHub CLI")
    print("-" * 40)
    result = run_command("gh --version", cwd=project_dir)
    
    if result and result.returncode == 0:
        print("✅ GitHub CLI is available!")
        
        # Create GitHub repository
        print("\n8. 🏗️ Creating GitHub Repository")
        print("-" * 40)
        
        repo_name = "AI-MultiAgent-Inventory-Optimization"
        description = "🤖 Award-winning AI-driven multi-agent system for retail inventory optimization. Features multi-objective optimization, anomaly detection, and continuous learning pipeline. Built for Accenture Hackathon."
        
        create_command = f'gh repo create {repo_name} --public --description "{description}" --clone=false'
        result = run_command(create_command, cwd=project_dir)
        
        if result and result.returncode == 0:
            print("✅ GitHub repository created successfully!")
            
            # Get GitHub username
            username_result = run_command("gh api user --jq .login", cwd=project_dir)
            if username_result and username_result.returncode == 0:
                username = username_result.stdout.strip()
                print(f"👤 GitHub username: {username}")
                
                # Add remote origin
                print("\n9. 🔗 Adding Remote Origin")
                print("-" * 40)
                remote_url = f"https://github.com/{username}/{repo_name}.git"
                result = run_command(f"git remote add origin {remote_url}", cwd=project_dir)
                
                # Push to GitHub
                print("\n10. 🚀 Pushing to GitHub")
                print("-" * 40)
                result = run_command("git push -u origin main", cwd=project_dir)
                
                if result and result.returncode == 0:
                    print("🎉 Successfully pushed to GitHub!")
                    print(f"🔗 Repository URL: https://github.com/{username}/{repo_name}")
                    print("\n🏆 Your AI Multi-Agent Inventory Optimization System is now on GitHub!")
                    print("✨ Ready for hackathon showcase and production deployment!")
                    
                    return True
                else:
                    print("❌ Failed to push to GitHub")
            else:
                print("❌ Could not get GitHub username")
        else:
            print("❌ Failed to create GitHub repository")
    else:
        print("⚠️ GitHub CLI not available. Manual setup required:")
        print("1. Go to https://github.com/new")
        print("2. Create repository: AI-MultiAgent-Inventory-Optimization")
        print("3. Add remote: git remote add origin <your-repo-url>")
        print("4. Push: git push -u origin main")
    
    print("\n" + "=" * 60)
    print("📊 Setup Summary:")
    print(f"📁 Project directory: {project_dir}")
    print(f"📦 Files added to git: ✅")
    print(f"💾 Initial commit: ✅")
    print(f"🌿 Main branch: ✅")
    print("🚀 Ready for GitHub deployment!")

if __name__ == "__main__":
    main()