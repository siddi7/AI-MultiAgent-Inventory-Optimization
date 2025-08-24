"""
Pricing API Routes
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel

router = APIRouter()
coordinator = None

class PriceUpdate(BaseModel):
    product_id: int
    new_price: float
    reason: str = "Manual price update"

@router.get("/prices/{product_id}")
async def get_product_price(product_id: int):
    """Get current price and strategy for a product"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        pricing_agent = None
        for agent_id, agent in coordinator.agents.items():
            if coordinator.agent_types[agent_id] == "pricing":
                pricing_agent = agent
                break
        
        if not pricing_agent:
            raise HTTPException(status_code=404, detail="Pricing agent not available")
        
        current_price = pricing_agent.current_prices.get(product_id)
        competitor_price = pricing_agent.competitor_prices.get(product_id)
        strategy = pricing_agent.pricing_strategies.get(product_id)
        
        return {
            "product_id": product_id,
            "current_price": current_price,
            "competitor_price": competitor_price,
            "price_elasticity": pricing_agent.price_elasticities.get(product_id),
            "strategy": strategy.__dict__ if strategy else None,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting price: {str(e)}")

@router.put("/prices/{product_id}")
async def update_product_price(product_id: int, update: PriceUpdate):
    """Update price for a specific product"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        pricing_agent = None
        for agent_id, agent in coordinator.agents.items():
            if coordinator.agent_types[agent_id] == "pricing":
                pricing_agent = agent
                break
        
        if not pricing_agent:
            raise HTTPException(status_code=404, detail="Pricing agent not available")
        
        old_price = pricing_agent.current_prices.get(product_id, 0)
        pricing_agent.current_prices[product_id] = update.new_price
        
        return {
            "status": "PRICE_UPDATED",
            "product_id": product_id,
            "old_price": old_price,
            "new_price": update.new_price,
            "reason": update.reason,
            "updated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating price: {str(e)}")

@router.get("/pricing/summary")
async def get_pricing_summary():
    """Get pricing summary across all products"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        pricing_agent = None
        for agent_id, agent in coordinator.agents.items():
            if coordinator.agent_types[agent_id] == "pricing":
                pricing_agent = agent
                break
        
        if not pricing_agent:
            raise HTTPException(status_code=404, detail="Pricing agent not available")
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_products": len(pricing_agent.current_prices),
            "active_strategies": len(pricing_agent.pricing_strategies),
            "performance": getattr(pricing_agent, 'pricing_performance', {}),
            "price_changes_today": 0,  # Would be calculated from history
            "avg_price": sum(pricing_agent.current_prices.values()) / len(pricing_agent.current_prices) if pricing_agent.current_prices else 0
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting pricing summary: {str(e)}")

def set_coordinator(agent_coordinator):
    global coordinator
    coordinator = agent_coordinator