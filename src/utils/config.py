"""
Configuration settings for the AI Multi-Agent Inventory Optimization System
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # Database
    DATABASE_URL: str = "postgresql://localhost:5432/inventory_optimization"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_PREFIX: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # External APIs
    HUGGINGFACE_TOKEN: Optional[str] = None
    
    # Agent Configuration
    MAX_AGENTS: int = 100
    AGENT_COMMUNICATION_TIMEOUT: int = 30
    COORDINATION_INTERVAL: int = 60
    
    # ML Model Configuration
    MODEL_UPDATE_INTERVAL: int = 3600  # seconds
    FORECAST_HORIZON_DAYS: int = 30
    BATCH_SIZE: int = 32
    LEARNING_RATE: float = 0.001
    
    # Business Rules
    SAFETY_STOCK_MULTIPLIER: float = 1.5
    REORDER_THRESHOLD_DAYS: int = 7
    MAX_INVENTORY_CAPACITY_UTILIZATION: float = 0.85
    
    # Monitoring
    PROMETHEUS_PORT: int = 9090
    HEALTH_CHECK_INTERVAL: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()