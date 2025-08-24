"""
AI-Driven Multi-Agent Inventory Optimization System
Main application entry point with FastAPI integration
"""

import asyncio
from contextlib import asynccontextmanager
from typing import Optional
import os
from dotenv import load_dotenv

# Conditional imports for development/production
try:
    from fastapi import FastAPI, HTTPException, Depends
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.middleware.gzip import GZipMiddleware
    import uvicorn
    from loguru import logger
except ImportError as e:
    print(f"Missing dependencies: {e}")
    print("Please install requirements: pip install -r requirements.txt")
    exit(1)

try:
    from src.agents.coordinator import AgentCoordinator
    from src.api.routes import inventory, forecasting, pricing, analytics, advanced
    from src.database.connection import DatabaseManager
    from src.utils.config import Settings
except ImportError as e:
    print(f"Missing local modules: {e}")
    print("Please ensure the project structure is correct")

# Load environment variables
load_dotenv()

# Global variables
agent_coordinator: Optional[AgentCoordinator] = None
db_manager: Optional[DatabaseManager] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    global agent_coordinator, db_manager
    
    # Startup
    logger.info("🚀 Starting AI Multi-Agent Inventory Optimization System")
    
    # Initialize database
    db_manager = DatabaseManager()
    await db_manager.initialize()
    
    # Initialize agent coordinator
    agent_coordinator = AgentCoordinator()
    await agent_coordinator.initialize()
    
    # Start agent coordination loop
    coordination_task = asyncio.create_task(agent_coordinator.run_coordination_loop())
    
    logger.info("✅ System initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down system...")
    coordination_task.cancel()
    await agent_coordinator.shutdown()
    await db_manager.close()
    logger.info("✅ System shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="AI Multi-Agent Inventory Optimization",
    description="Advanced multi-agent system for retail inventory optimization using AI/ML",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include API routes
app.include_router(inventory.router, prefix="/api/v1/inventory", tags=["inventory"])
app.include_router(forecasting.router, prefix="/api/v1/forecasting", tags=["forecasting"])
app.include_router(pricing.router, prefix="/api/v1/pricing", tags=["pricing"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
app.include_router(advanced.router, prefix="/api/v1/advanced", tags=["advanced-analytics"])


@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "message": "AI Multi-Agent Inventory Optimization System",
        "version": "1.0.0",
        "status": "operational",
        "agents_active": len(agent_coordinator.agents) if agent_coordinator else 0,
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        db_status = await db_manager.health_check() if db_manager else False
        
        # Check agent coordinator
        coordinator_status = agent_coordinator.is_healthy() if agent_coordinator else False
        
        if db_status and coordinator_status:
            return {"status": "healthy", "database": "connected", "agents": "operational"}
        else:
            raise HTTPException(status_code=503, detail="Service unhealthy")
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Health check failed")


if __name__ == "__main__":
    settings = Settings()
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )