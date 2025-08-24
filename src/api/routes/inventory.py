"""
Inventory API Routes
FastAPI routes for inventory management and monitoring
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
import asyncio

router = APIRouter()

# Pydantic models for request/response
class InventoryStatus(BaseModel):
    product_id: int
    store_id: int
    current_stock: int
    reorder_point: int
    max_stock: int
    last_updated: datetime
    status: str = Field(..., description="LOW, NORMAL, HIGH, CRITICAL")

class ReorderRequest(BaseModel):
    product_id: int
    store_id: int
    quantity: int
    urgency: str = Field(..., description="LOW, MEDIUM, HIGH, CRITICAL")
    reason: str

class InventoryUpdate(BaseModel):
    product_id: int
    store_id: int
    new_stock_level: int
    reason: str = "Manual update"

class InventoryAlert(BaseModel):
    alert_id: str
    product_id: int
    store_id: int
    alert_type: str
    message: str
    severity: str
    timestamp: datetime

# Global variable to store coordinator (will be set by main app)
coordinator = None

def get_coordinator():
    """Dependency to get the agent coordinator"""
    global coordinator
    if coordinator is None:
        raise HTTPException(status_code=503, detail="Agent coordinator not available")
    return coordinator

@router.get("/status", response_model=Dict[str, Any])
async def get_inventory_status(
    product_id: Optional[int] = Query(None, description="Filter by product ID"),
    store_id: Optional[int] = Query(None, description="Filter by store ID"),
    low_stock_only: bool = Query(False, description="Show only low stock items"),
    coord = Depends(get_coordinator)
):
    """Get current inventory status across all stores"""
    try:
        # Get inventory agents
        inventory_agents = [
            agent for agent_id, agent in coord.agents.items()
            if coord.agent_types[agent_id] == "inventory_monitor"
        ]
        
        if not inventory_agents:
            raise HTTPException(status_code=404, detail="No inventory agents available")
        
        all_inventory = []
        
        for agent in inventory_agents:
            try:
                # Create query message
                from src.agents.base_agent import Message, MessageType
                
                query_message = Message(
                    sender_id="api_client",
                    receiver_id=agent.agent_id,
                    message_type=MessageType.REQUEST,
                    topic="inventory_query",
                    payload={
                        "product_id": product_id,
                        "store_id": store_id
                    },
                    requires_response=True
                )
                
                # Send query and wait for response (simplified)
                agent_status = agent.get_status()
                store_inventory = {
                    "store_id": agent.store_id,
                    "agent_id": agent.agent_id,
                    "total_items": agent_status.get("metrics", {}).get("total_items", 0),
                    "low_stock_items": agent_status.get("metrics", {}).get("low_stock_items", 0),
                    "capacity_utilization": agent_status.get("metrics", {}).get("capacity_utilization", 0)
                }
                
                all_inventory.append(store_inventory)
                
            except Exception as e:
                continue
        
        # Filter if requested
        if low_stock_only:
            all_inventory = [inv for inv in all_inventory if inv.get("low_stock_items", 0) > 0]
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_stores": len(all_inventory),
            "query_filters": {
                "product_id": product_id,
                "store_id": store_id,
                "low_stock_only": low_stock_only
            },
            "inventory_status": all_inventory,
            "summary": {
                "total_low_stock_items": sum(inv.get("low_stock_items", 0) for inv in all_inventory),
                "avg_capacity_utilization": sum(inv.get("capacity_utilization", 0) for inv in all_inventory) / len(all_inventory) if all_inventory else 0
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting inventory status: {str(e)}")

@router.get("/alerts", response_model=List[InventoryAlert])
async def get_inventory_alerts(
    severity: Optional[str] = Query(None, description="Filter by severity: LOW, MEDIUM, HIGH, CRITICAL"),
    store_id: Optional[int] = Query(None, description="Filter by store ID"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of alerts to return"),
    coord = Depends(get_coordinator)
):
    """Get recent inventory alerts"""
    try:
        # This would typically query from database or cache
        # For demo, we'll return simulated alerts
        
        import random
        from datetime import timedelta
        
        sample_alerts = []
        alert_types = ["LOW_STOCK", "CRITICAL_STOCK", "OVERSTOCK", "EXPIRY_WARNING"]
        severities = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        
        for i in range(min(limit, 20)):
            alert = InventoryAlert(
                alert_id=f"ALERT_{i+1:03d}",
                product_id=random.randint(1000, 1050),
                store_id=random.randint(1, 5),
                alert_type=random.choice(alert_types),
                message=f"Stock level alert for product {random.randint(1000, 1050)}",
                severity=random.choice(severities),
                timestamp=datetime.now() - timedelta(minutes=random.randint(1, 1440))
            )
            
            # Apply filters
            if severity and alert.severity != severity:
                continue
            if store_id and alert.store_id != store_id:
                continue
                
            sample_alerts.append(alert)
        
        # Sort by timestamp (newest first)
        sample_alerts.sort(key=lambda x: x.timestamp, reverse=True)
        
        return sample_alerts[:limit]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting alerts: {str(e)}")

@router.post("/reorder", response_model=Dict[str, Any])
async def create_reorder_request(
    request: ReorderRequest,
    coord = Depends(get_coordinator)
):
    """Create a reorder request for a product"""
    try:
        # Find the appropriate inventory agent for the store
        target_agent = None
        for agent_id, agent in coord.agents.items():
            if (coord.agent_types[agent_id] == "inventory_monitor" and 
                hasattr(agent, 'store_id') and agent.store_id == request.store_id):
                target_agent = agent
                break
        
        if not target_agent:
            raise HTTPException(
                status_code=404, 
                detail=f"No inventory agent found for store {request.store_id}"
            )
        
        # Create reorder message
        from src.agents.base_agent import Message, MessageType
        
        reorder_message = Message(
            sender_id="api_client",
            receiver_id=target_agent.agent_id,
            message_type=MessageType.REQUEST,
            topic="reorder_request",
            payload={
                "product_id": request.product_id,
                "store_id": request.store_id,
                "quantity": request.quantity,
                "urgency": request.urgency,
                "reason": request.reason,
                "requested_by": "api_client",
                "timestamp": datetime.now().isoformat()
            },
            requires_response=True
        )
        
        # Send the message
        await coord.send_message(reorder_message)
        
        return {
            "status": "REQUEST_SUBMITTED",
            "request_id": f"REQ_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "product_id": request.product_id,
            "store_id": request.store_id,
            "quantity": request.quantity,
            "urgency": request.urgency,
            "submitted_at": datetime.now().isoformat(),
            "message": "Reorder request has been submitted to the inventory agent"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating reorder request: {str(e)}")

@router.put("/update", response_model=Dict[str, Any])
async def update_inventory(
    update: InventoryUpdate,
    coord = Depends(get_coordinator)
):
    """Update inventory levels for a product at a specific store"""
    try:
        # Find the appropriate inventory agent
        target_agent = None
        for agent_id, agent in coord.agents.items():
            if (coord.agent_types[agent_id] == "inventory_monitor" and 
                hasattr(agent, 'store_id') and agent.store_id == update.store_id):
                target_agent = agent
                break
        
        if not target_agent:
            raise HTTPException(
                status_code=404, 
                detail=f"No inventory agent found for store {update.store_id}"
            )
        
        # Create update message
        from src.agents.base_agent import Message, MessageType
        
        update_message = Message(
            sender_id="api_client",
            receiver_id=target_agent.agent_id,
            message_type=MessageType.NOTIFICATION,
            topic="stock_update",
            payload={
                "product_id": update.product_id,
                "store_id": update.store_id,
                "new_stock": update.new_stock_level,
                "reason": update.reason,
                "updated_by": "api_client",
                "timestamp": datetime.now().isoformat()
            }
        )
        
        # Send the message
        await coord.send_message(update_message)
        
        return {
            "status": "UPDATE_SUBMITTED",
            "product_id": update.product_id,
            "store_id": update.store_id,
            "new_stock_level": update.new_stock_level,
            "reason": update.reason,
            "updated_at": datetime.now().isoformat(),
            "message": "Stock update has been submitted to the inventory agent"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating inventory: {str(e)}")

@router.get("/capacity", response_model=Dict[str, Any])
async def get_warehouse_capacity(
    store_id: Optional[int] = Query(None, description="Filter by store ID"),
    coord = Depends(get_coordinator)
):
    """Get warehouse capacity information"""
    try:
        capacity_info = []
        
        inventory_agents = [
            agent for agent_id, agent in coord.agents.items()
            if coord.agent_types[agent_id] == "inventory_monitor"
        ]
        
        for agent in inventory_agents:
            if store_id and hasattr(agent, 'store_id') and agent.store_id != store_id:
                continue
            
            agent_status = agent.get_status()
            metrics = agent_status.get("metrics", {})
            
            capacity_info.append({
                "store_id": getattr(agent, 'store_id', 0),
                "agent_id": agent.agent_id,
                "capacity_utilization": metrics.get("capacity_utilization", 0),
                "total_items": metrics.get("total_items", 0),
                "utilization_status": "HIGH" if metrics.get("capacity_utilization", 0) > 0.8 else 
                                   "MEDIUM" if metrics.get("capacity_utilization", 0) > 0.6 else "LOW"
            })
        
        return {
            "timestamp": datetime.now().isoformat(),
            "capacity_summary": capacity_info,
            "total_stores": len(capacity_info),
            "avg_utilization": sum(c.get("capacity_utilization", 0) for c in capacity_info) / len(capacity_info) if capacity_info else 0,
            "high_utilization_stores": len([c for c in capacity_info if c.get("capacity_utilization", 0) > 0.8])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting capacity info: {str(e)}")

@router.get("/recommendations", response_model=Dict[str, Any])
async def get_reorder_recommendations(
    store_id: Optional[int] = Query(None, description="Filter by store ID"),
    urgency: Optional[str] = Query(None, description="Filter by urgency level"),
    coord = Depends(get_coordinator)
):
    """Get current reorder recommendations"""
    try:
        all_recommendations = []
        
        inventory_agents = [
            agent for agent_id, agent in coord.agents.items()
            if coord.agent_types[agent_id] == "inventory_monitor"
        ]
        
        for agent in inventory_agents:
            if store_id and hasattr(agent, 'store_id') and agent.store_id != store_id:
                continue
            
            # Get recommendations from agent
            if hasattr(agent, 'reorder_recommendations'):
                for rec in agent.reorder_recommendations:
                    if urgency and rec.urgency_level != urgency:
                        continue
                    
                    all_recommendations.append({
                        "product_id": rec.product_id,
                        "store_id": rec.store_id,
                        "current_stock": rec.current_stock,
                        "recommended_quantity": rec.recommended_order_quantity,
                        "urgency": rec.urgency_level,
                        "reason": rec.reason,
                        "expected_delivery": rec.expected_delivery.isoformat(),
                        "cost_estimate": rec.cost_estimate
                    })
        
        # Sort by urgency (CRITICAL > HIGH > MEDIUM > LOW)
        urgency_order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
        all_recommendations.sort(
            key=lambda x: urgency_order.get(x["urgency"], 0), 
            reverse=True
        )
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_recommendations": len(all_recommendations),
            "recommendations": all_recommendations,
            "urgency_breakdown": {
                "critical": len([r for r in all_recommendations if r["urgency"] == "CRITICAL"]),
                "high": len([r for r in all_recommendations if r["urgency"] == "HIGH"]),
                "medium": len([r for r in all_recommendations if r["urgency"] == "MEDIUM"]),
                "low": len([r for r in all_recommendations if r["urgency"] == "LOW"])
            },
            "filters_applied": {
                "store_id": store_id,
                "urgency": urgency
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting recommendations: {str(e)}")

# Set coordinator function to be called by main app
def set_coordinator(agent_coordinator):
    """Set the global coordinator reference"""
    global coordinator
    coordinator = agent_coordinator