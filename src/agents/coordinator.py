"""
Agent Coordinator for Multi-Agent Inventory Optimization System
Manages agent lifecycle, communication, and coordination
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from loguru import logger
import json

from .base_agent import BaseAgent, Message, AgentStatus, MessageType
from .demand_forecast_agent import DemandForecastAgent
from .inventory_monitor_agent import InventoryMonitorAgent
from .pricing_agent import PricingAgent
from .supplier_agent import SupplierAgent
from .customer_agent import CustomerAgent
from ..utils.config import settings


@dataclass
class CoordinationRule:
    """Rules for agent coordination"""
    trigger_event: str
    involved_agents: List[str]
    coordination_logic: str
    priority: int = 1


class AgentCoordinator:
    """
    Central coordinator for managing multi-agent system
    """
    
    def __init__(self):
        self.agents: Dict[str, BaseAgent] = {}
        self.agent_types: Dict[str, str] = {}
        self.message_queue = asyncio.Queue()
        self.coordination_rules: List[CoordinationRule] = []
        self.is_running = False
        self.coordination_interval = settings.COORDINATION_INTERVAL
        
        # Performance metrics
        self.metrics = {
            "total_messages": 0,
            "coordination_cycles": 0,
            "agent_failures": 0,
            "system_uptime": 0
        }
        
        self.start_time = datetime.now()
        
        logger.info("🎯 Agent Coordinator initialized")
    
    async def initialize(self) -> None:
        """Initialize the coordinator and all agents"""
        try:
            await self._setup_coordination_rules()
            await self._create_agents()
            await self._initialize_agents()
            
            self.is_running = True
            logger.info("✅ Agent Coordinator initialization complete")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Agent Coordinator: {e}")
            raise
    
    async def shutdown(self) -> None:
        """Shutdown all agents and coordinator"""
        logger.info("🛑 Shutting down Agent Coordinator")
        self.is_running = False
        
        # Shutdown all agents
        shutdown_tasks = []
        for agent in self.agents.values():
            shutdown_tasks.append(agent.shutdown())
        
        if shutdown_tasks:
            await asyncio.gather(*shutdown_tasks, return_exceptions=True)
        
        self.agents.clear()
        logger.info("✅ Agent Coordinator shutdown complete")
    
    async def register_agent(self, agent: BaseAgent) -> None:
        """Register a new agent with the coordinator"""
        self.agents[agent.agent_id] = agent
        self.agent_types[agent.agent_id] = agent.agent_type
        
        # Set the coordinator send method for the agent
        agent.set_coordinator_send(self._route_message)
        
        logger.info(f"📝 Registered agent {agent.agent_id} ({agent.agent_type})")
    
    async def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent from the coordinator"""
        if agent_id in self.agents:
            await self.agents[agent_id].shutdown()
            del self.agents[agent_id]
            del self.agent_types[agent_id]
            logger.info(f"📤 Unregistered agent {agent_id}")
    
    async def send_message(self, message: Message) -> None:
        """Send a message through the coordinator"""
        await self.message_queue.put(message)
        self.metrics["total_messages"] += 1
    
    async def broadcast_message(self, message: Message, agent_types: List[str] = None) -> None:
        """Broadcast a message to all agents or specific agent types"""
        targets = []
        
        if agent_types:
            targets = [aid for aid, atype in self.agent_types.items() if atype in agent_types]
        else:
            targets = list(self.agents.keys())
        
        for agent_id in targets:
            if agent_id != message.sender_id:  # Don't send to sender
                msg_copy = Message(
                    sender_id=message.sender_id,
                    receiver_id=agent_id,
                    message_type=message.message_type,
                    topic=message.topic,
                    payload=message.payload.copy(),
                    priority=message.priority
                )
                await self.send_message(msg_copy)
    
    async def run_coordination_loop(self) -> None:
        """Main coordination loop"""
        logger.info("🔄 Starting coordination loop")
        
        while self.is_running:
            try:
                # Process messages
                await self._process_messages()
                
                # Run coordination logic
                await self._coordinate_agents()
                
                # Health checks
                await self._health_check_agents()
                
                # Update metrics
                self._update_metrics()
                
                self.metrics["coordination_cycles"] += 1
                
                # Wait for next cycle
                await asyncio.sleep(1)  # Quick message processing
                
            except Exception as e:
                logger.error(f"Error in coordination loop: {e}")
                await asyncio.sleep(5)  # Longer wait on error
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        uptime = (datetime.now() - self.start_time).total_seconds()
        self.metrics["system_uptime"] = uptime
        
        agent_statuses = {}
        for agent_id, agent in self.agents.items():
            agent_statuses[agent_id] = agent.get_status()
        
        return {
            "coordinator_status": "running" if self.is_running else "stopped",
            "total_agents": len(self.agents),
            "agent_types": dict(self.agent_types),
            "metrics": self.metrics.copy(),
            "agents": agent_statuses,
            "message_queue_size": self.message_queue.qsize()
        }
    
    def is_healthy(self) -> bool:
        """Check if the coordinator and agents are healthy"""
        if not self.is_running:
            return False
        
        # Check if critical agents are running
        critical_types = ["demand_forecast", "inventory_monitor", "pricing"]
        for agent_type in critical_types:
            if not any(self.agent_types[aid] == agent_type for aid in self.agents):
                return False
        
        # Check agent health
        for agent in self.agents.values():
            if agent.status in [AgentStatus.ERROR, AgentStatus.SHUTDOWN]:
                return False
        
        return True
    
    async def _create_agents(self) -> None:
        """Create all required agents"""
        # Demand Forecast Agent
        forecast_agent = DemandForecastAgent(
            agent_id="demand_forecast_001",
            config={"forecast_horizon": settings.FORECAST_HORIZON_DAYS}
        )
        await self.register_agent(forecast_agent)
        
        # Inventory Monitor Agents (one per store/warehouse)
        for store_id in range(1, 6):  # Create 5 inventory monitor agents
            inventory_agent = InventoryMonitorAgent(
                agent_id=f"inventory_monitor_{store_id:03d}",
                config={"store_id": store_id, "reorder_threshold": settings.REORDER_THRESHOLD_DAYS}
            )
            await self.register_agent(inventory_agent)
        
        # Pricing Agent
        pricing_agent = PricingAgent(
            agent_id="pricing_001",
            config={"elasticity_model": "advanced", "competitor_analysis": True}
        )
        await self.register_agent(pricing_agent)
        
        # Supplier Agents
        for supplier_id in range(1, 4):  # Create 3 supplier agents
            supplier_agent = SupplierAgent(
                agent_id=f"supplier_{supplier_id:03d}",
                config={"supplier_id": supplier_id, "lead_times": {"default": 7}}
            )
            await self.register_agent(supplier_agent)
        
        # Customer Agent
        customer_agent = CustomerAgent(
            agent_id="customer_001",
            config={"sentiment_analysis": True, "behavior_tracking": True}
        )
        await self.register_agent(customer_agent)
        
        logger.info(f"📊 Created {len(self.agents)} agents")
    
    async def _initialize_agents(self) -> None:
        """Initialize all registered agents"""
        init_tasks = []
        for agent in self.agents.values():
            init_tasks.append(agent.initialize())
        
        if init_tasks:
            results = await asyncio.gather(*init_tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    agent_id = list(self.agents.keys())[i]
                    logger.error(f"Failed to initialize agent {agent_id}: {result}")
                    self.metrics["agent_failures"] += 1
    
    async def _setup_coordination_rules(self) -> None:
        """Setup coordination rules between agents"""
        self.coordination_rules = [
            CoordinationRule(
                trigger_event="low_stock_alert",
                involved_agents=["inventory_monitor", "supplier", "demand_forecast"],
                coordination_logic="reorder_optimization",
                priority=5
            ),
            CoordinationRule(
                trigger_event="demand_spike",
                involved_agents=["demand_forecast", "pricing", "inventory_monitor"],
                coordination_logic="dynamic_adjustment",
                priority=4
            ),
            CoordinationRule(
                trigger_event="pricing_update",
                involved_agents=["pricing", "demand_forecast", "customer"],
                coordination_logic="impact_analysis",
                priority=3
            ),
            CoordinationRule(
                trigger_event="supplier_delay",
                involved_agents=["supplier", "inventory_monitor", "customer"],
                coordination_logic="contingency_planning",
                priority=5
            )
        ]
        
        logger.info(f"📋 Setup {len(self.coordination_rules)} coordination rules")
    
    async def _process_messages(self) -> None:
        """Process messages in the queue"""
        while not self.message_queue.empty():
            try:
                message = await asyncio.wait_for(self.message_queue.get(), timeout=0.1)
                await self._route_message(message)
            except asyncio.TimeoutError:
                break
            except Exception as e:
                logger.error(f"Error processing message: {e}")
    
    async def _route_message(self, message: Message) -> None:
        """Route message to the appropriate agent"""
        if message.receiver_id in self.agents:
            try:
                await self.agents[message.receiver_id].receive_message(message)
            except Exception as e:
                logger.error(f"Error routing message to {message.receiver_id}: {e}")
        else:
            logger.warning(f"Unknown receiver: {message.receiver_id}")
    
    async def _coordinate_agents(self) -> None:
        """Execute coordination logic based on rules"""
        # This is where advanced coordination algorithms would go
        # For now, we'll implement basic coordination patterns
        
        # Check for coordination triggers every few cycles
        if self.metrics["coordination_cycles"] % 10 == 0:
            await self._check_system_coordination()
    
    async def _check_system_coordination(self) -> None:
        """Check if system-wide coordination is needed"""
        # Example: Balance inventory across stores
        inventory_agents = [
            agent for agent_id, agent in self.agents.items()
            if self.agent_types[agent_id] == "inventory_monitor"
        ]
        
        if len(inventory_agents) > 1:
            # Send coordination message to balance inventory
            coord_message = Message(
                sender_id="coordinator",
                receiver_id="all_inventory",
                message_type=MessageType.COORDINATION,
                topic="inventory_balance",
                payload={"action": "balance_check", "timestamp": datetime.now().isoformat()}
            )
            
            await self.broadcast_message(coord_message, ["inventory_monitor"])
    
    async def _health_check_agents(self) -> None:
        """Perform health checks on all agents"""
        current_time = datetime.now()
        
        for agent_id, agent in self.agents.items():
            # Check if agent is responsive
            if agent.status == AgentStatus.ERROR:
                logger.warning(f"⚠️ Agent {agent_id} is in error state")
                self.metrics["agent_failures"] += 1
            
            # Check last activity
            time_diff = current_time - agent.last_activity
            if time_diff > timedelta(minutes=5):  # No activity for 5 minutes
                logger.warning(f"⚠️ Agent {agent_id} inactive for {time_diff}")
    
    def _update_metrics(self) -> None:
        """Update system metrics"""
        uptime = (datetime.now() - self.start_time).total_seconds()
        self.metrics["system_uptime"] = uptime