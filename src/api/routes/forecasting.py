"""
Forecasting API Routes
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel

router = APIRouter()
coordinator = None

class ForecastRequest(BaseModel):
    product_id: int
    horizon_days: int = 30

@router.get("/forecast/{product_id}")
async def get_product_forecast(
    product_id: int,
    days: int = Query(30, ge=1, le=90, description="Forecast horizon in days")
):
    """Get demand forecast for a specific product"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        # Find demand forecast agent
        forecast_agent = None
        for agent_id, agent in coordinator.agents.items():
            if coordinator.agent_types[agent_id] == "demand_forecast":
                forecast_agent = agent
                break
        
        if not forecast_agent:
            raise HTTPException(status_code=404, detail="Forecast agent not available")
        
        # Get forecast from agent
        forecast_data = forecast_agent.forecasts.get(product_id, {})
        
        if not forecast_data:
            return {
                "product_id": product_id,
                "message": "No forecast available for this product",
                "forecast": None
            }
        
        return {
            "product_id": product_id,
            "forecast_horizon_days": days,
            "generated_at": forecast_data.get("generated_at"),
            "model_type": forecast_data.get("forecast_type", "ensemble"),
            "daily_forecasts": forecast_data.get("daily_forecasts", [])[:days],
            "average_forecast": forecast_data.get("average_forecast", 0),
            "performance": forecast_data.get("model_performance", {})
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting forecast: {str(e)}")

@router.get("/forecasts/summary")
async def get_forecasts_summary():
    """Get summary of all available forecasts"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        forecast_agent = None
        for agent_id, agent in coordinator.agents.items():
            if coordinator.agent_types[agent_id] == "demand_forecast":
                forecast_agent = agent
                break
        
        if not forecast_agent:
            raise HTTPException(status_code=404, detail="Forecast agent not available")
        
        forecasts = forecast_agent.forecasts
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_products_with_forecasts": len(forecasts),
            "model_performance": forecast_agent.model_performance,
            "forecast_summary": [
                {
                    "product_id": product_id,
                    "average_forecast": data.get("average_forecast", 0),
                    "generated_at": data.get("generated_at"),
                    "horizon_days": data.get("horizon_days", 30)
                }
                for product_id, data in list(forecasts.items())[:20]  # Limit to 20
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting forecasts summary: {str(e)}")

def set_coordinator(agent_coordinator):
    global coordinator
    coordinator = agent_coordinator