"""
Analytics API Routes
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

router = APIRouter()
coordinator = None

@router.get("/system/health")
async def get_system_health():
    """Get overall system health and performance"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        system_status = coordinator.get_system_status()
        
        # Calculate health score
        total_agents = system_status.get("total_agents", 0)
        healthy_agents = 0
        
        for agent_data in system_status.get("agents", {}).values():
            if agent_data.get("status") == "active":
                healthy_agents += 1
        
        health_score = (healthy_agents / total_agents) * 100 if total_agents > 0 else 0
        
        return {
            "timestamp": datetime.now().isoformat(),
            "health_score": round(health_score, 1),
            "status": "HEALTHY" if health_score >= 80 else "DEGRADED" if health_score >= 50 else "UNHEALTHY",
            "total_agents": total_agents,
            "healthy_agents": healthy_agents,
            "system_metrics": system_status.get("metrics", {}),
            "agent_summary": {
                agent_type: len([a for a in system_status.get("agents", {}).values() 
                               if a.get("agent_type") == agent_type])
                for agent_type in ["demand_forecast", "inventory_monitor", "pricing", "supplier", "customer"]
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting system health: {str(e)}")

@router.get("/performance/metrics")
async def get_performance_metrics():
    """Get system performance metrics"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        system_status = coordinator.get_system_status()
        
        # Aggregate metrics from all agents
        total_messages = sum(
            agent.get("metrics", {}).get("messages_sent", 0) + 
            agent.get("metrics", {}).get("messages_received", 0)
            for agent in system_status.get("agents", {}).values()
        )
        
        total_tasks = sum(
            agent.get("metrics", {}).get("tasks_completed", 0)
            for agent in system_status.get("agents", {}).values()
        )
        
        total_errors = sum(
            agent.get("metrics", {}).get("errors", 0)
            for agent in system_status.get("agents", {}).values()
        )
        
        return {
            "timestamp": datetime.now().isoformat(),
            "system_uptime": system_status.get("metrics", {}).get("system_uptime", 0),
            "total_messages_processed": total_messages,
            "total_tasks_completed": total_tasks,
            "total_errors": total_errors,
            "error_rate": (total_errors / max(total_tasks, 1)) * 100,
            "coordination_cycles": system_status.get("metrics", {}).get("coordination_cycles", 0),
            "message_queue_size": system_status.get("message_queue_size", 0)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting performance metrics: {str(e)}")

@router.get("/agents/status")
async def get_agents_status():
    """Get detailed status of all agents"""
    try:
        if not coordinator:
            raise HTTPException(status_code=503, detail="Service unavailable")
        
        system_status = coordinator.get_system_status()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_agents": system_status.get("total_agents", 0),
            "agents": system_status.get("agents", {}),
            "agent_types": system_status.get("agent_types", {}),
            "coordinator_status": system_status.get("coordinator_status", "unknown")
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting agents status: {str(e)}")

def set_coordinator(agent_coordinator):
    global coordinator
    coordinator = agent_coordinator