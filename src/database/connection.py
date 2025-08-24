"""
Database Connection Manager
Handles database connections and operations for the multi-agent system
"""

import asyncio
import asyncpg
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text
from typing import Optional, Dict, List, Any
from datetime import datetime
import json
from loguru import logger

from ..utils.config import settings

Base = declarative_base()


class InventoryRecord(Base):
    """Inventory table model"""
    __tablename__ = 'inventory'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, nullable=False, index=True)
    store_id = Column(Integer, nullable=False, index=True)
    stock_level = Column(Integer, nullable=False)
    reorder_point = Column(Integer, nullable=False)
    max_stock = Column(Integer, nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow)


class ForecastRecord(Base):
    """Forecast table model"""
    __tablename__ = 'forecasts'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, nullable=False, index=True)
    forecast_date = Column(DateTime, nullable=False, index=True)
    forecast_value = Column(Float, nullable=False)
    confidence_interval_lower = Column(Float)
    confidence_interval_upper = Column(Float)
    model_type = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class PriceRecord(Base):
    """Pricing table model"""
    __tablename__ = 'prices'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, nullable=False, index=True)
    price = Column(Float, nullable=False)
    competitor_price = Column(Float)
    strategy_type = Column(String(50))
    effective_date = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String(100))


class AgentLog(Base):
    """Agent activity log table"""
    __tablename__ = 'agent_logs'
    
    id = Column(Integer, primary_key=True)
    agent_id = Column(String(100), nullable=False, index=True)
    agent_type = Column(String(50), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)
    event_data = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class DatabaseManager:
    """Database connection and operations manager"""
    
    def __init__(self):
        self.pg_engine = None
        self.pg_session = None
        self.redis_client = None
        self.is_initialized = False
        
    async def initialize(self) -> None:
        """Initialize database connections"""
        try:
            # Initialize PostgreSQL connection
            await self._init_postgresql()
            
            # Initialize Redis connection
            await self._init_redis()
            
            # Create tables
            await self._create_tables()
            
            self.is_initialized = True
            logger.info("✅ Database connections initialized")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize database: {e}")
            raise
    
    async def _init_postgresql(self) -> None:
        """Initialize PostgreSQL connection"""
        try:
            # For demo, we'll use SQLite instead of PostgreSQL
            database_url = "sqlite+aiosqlite:///./inventory_optimization.db"
            
            self.pg_engine = create_async_engine(
                database_url,
                echo=settings.DEBUG,
                future=True
            )
            
            self.pg_session = sessionmaker(
                self.pg_engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            logger.info("📊 PostgreSQL connection initialized")
            
        except Exception as e:
            logger.error(f"Error initializing PostgreSQL: {e}")
            # For demo, continue without database
            pass
    
    async def _init_redis(self) -> None:
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
            
            # Test connection
            await self.redis_client.ping()
            logger.info("🔴 Redis connection initialized")
            
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}. Using in-memory cache.")
            # Use a simple in-memory dict as fallback
            self.redis_client = InMemoryCache()
    
    async def _create_tables(self) -> None:
        """Create database tables"""
        try:
            if self.pg_engine:
                async with self.pg_engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
                logger.info("📋 Database tables created")
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
    
    async def close(self) -> None:
        """Close database connections"""
        try:
            if self.pg_engine:
                await self.pg_engine.dispose()
            
            if self.redis_client and hasattr(self.redis_client, 'close'):
                await self.redis_client.close()
            
            logger.info("🔒 Database connections closed")
            
        except Exception as e:
            logger.error(f"Error closing database connections: {e}")
    
    async def health_check(self) -> bool:
        """Check database health"""
        try:
            # Check Redis
            if hasattr(self.redis_client, 'ping'):
                await self.redis_client.ping()
            
            # Check PostgreSQL
            if self.pg_engine:
                async with self.pg_engine.begin() as conn:
                    await conn.execute("SELECT 1")
            
            return True
            
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    # Inventory Operations
    async def save_inventory_record(self, product_id: int, store_id: int, 
                                  stock_level: int, reorder_point: int, 
                                  max_stock: int) -> None:
        """Save inventory record"""
        try:
            if not self.pg_session:
                return
            
            async with self.pg_session() as session:
                record = InventoryRecord(
                    product_id=product_id,
                    store_id=store_id,
                    stock_level=stock_level,
                    reorder_point=reorder_point,
                    max_stock=max_stock
                )
                session.add(record)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error saving inventory record: {e}")
    
    async def get_inventory_records(self, product_id: Optional[int] = None, 
                                  store_id: Optional[int] = None) -> List[Dict]:
        """Get inventory records"""
        try:
            if not self.pg_session:
                return []
            
            async with self.pg_session() as session:
                query = session.query(InventoryRecord)
                
                if product_id:
                    query = query.filter(InventoryRecord.product_id == product_id)
                if store_id:
                    query = query.filter(InventoryRecord.store_id == store_id)
                
                result = await query.all()
                
                return [
                    {
                        'id': r.id,
                        'product_id': r.product_id,
                        'store_id': r.store_id,
                        'stock_level': r.stock_level,
                        'reorder_point': r.reorder_point,
                        'max_stock': r.max_stock,
                        'last_updated': r.last_updated.isoformat()
                    }
                    for r in result
                ]
                
        except Exception as e:
            logger.error(f"Error getting inventory records: {e}")
            return []
    
    # Forecast Operations
    async def save_forecast(self, product_id: int, forecast_date: datetime,
                          forecast_value: float, model_type: str,
                          confidence_lower: Optional[float] = None,
                          confidence_upper: Optional[float] = None) -> None:
        """Save forecast record"""
        try:
            if not self.pg_session:
                return
            
            async with self.pg_session() as session:
                record = ForecastRecord(
                    product_id=product_id,
                    forecast_date=forecast_date,
                    forecast_value=forecast_value,
                    confidence_interval_lower=confidence_lower,
                    confidence_interval_upper=confidence_upper,
                    model_type=model_type
                )
                session.add(record)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error saving forecast: {e}")
    
    # Price Operations
    async def save_price_record(self, product_id: int, price: float,
                              competitor_price: Optional[float] = None,
                              strategy_type: Optional[str] = None,
                              created_by: Optional[str] = None) -> None:
        """Save price record"""
        try:
            if not self.pg_session:
                return
            
            async with self.pg_session() as session:
                record = PriceRecord(
                    product_id=product_id,
                    price=price,
                    competitor_price=competitor_price,
                    strategy_type=strategy_type,
                    created_by=created_by
                )
                session.add(record)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error saving price record: {e}")
    
    # Agent Log Operations
    async def log_agent_event(self, agent_id: str, agent_type: str,
                            event_type: str, event_data: Dict[str, Any]) -> None:
        """Log agent event"""
        try:
            if not self.pg_session:
                return
            
            async with self.pg_session() as session:
                record = AgentLog(
                    agent_id=agent_id,
                    agent_type=agent_type,
                    event_type=event_type,
                    event_data=json.dumps(event_data)
                )
                session.add(record)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error logging agent event: {e}")
    
    # Cache Operations (Redis)
    async def cache_set(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Set cache value"""
        try:
            if isinstance(value, dict) or isinstance(value, list):
                value = json.dumps(value)
            
            if hasattr(self.redis_client, 'setex'):
                await self.redis_client.setex(key, ttl, value)
            else:
                # Fallback for in-memory cache
                await self.redis_client.set(key, value, ttl)
                
        except Exception as e:
            logger.error(f"Error setting cache: {e}")
    
    async def cache_get(self, key: str) -> Optional[Any]:
        """Get cache value"""
        try:
            if hasattr(self.redis_client, 'get'):
                value = await self.redis_client.get(key)
            else:
                value = await self.redis_client.get(key)
            
            if value:
                try:
                    return json.loads(value)
                except json.JSONDecodeError:
                    return value
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting cache: {e}")
            return None
    
    async def cache_delete(self, key: str) -> None:
        """Delete cache value"""
        try:
            if hasattr(self.redis_client, 'delete'):
                await self.redis_client.delete(key)
            else:
                await self.redis_client.delete(key)
                
        except Exception as e:
            logger.error(f"Error deleting cache: {e}")


class InMemoryCache:
    """Simple in-memory cache as Redis fallback"""
    
    def __init__(self):
        self.cache = {}
        self.ttl = {}
    
    async def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        self.cache[key] = value
        self.ttl[key] = datetime.now().timestamp() + ttl
    
    async def get(self, key: str) -> Optional[Any]:
        if key in self.cache:
            if datetime.now().timestamp() < self.ttl.get(key, 0):
                return self.cache[key]
            else:
                # Expired
                self.cache.pop(key, None)
                self.ttl.pop(key, None)
        return None
    
    async def delete(self, key: str) -> None:
        self.cache.pop(key, None)
        self.ttl.pop(key, None)
    
    async def ping(self) -> bool:
        return True