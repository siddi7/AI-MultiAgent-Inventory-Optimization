"""
Base Agent Class for Multi-Agent Inventory Optimization System
"""

import asyncio
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Any, Optional, Callable
from loguru import logger
import json


class AgentStatus(Enum):
    """Agent status enumeration"""
    INITIALIZING = "initializing"
    ACTIVE = "active"
    BUSY = "busy"
    IDLE = "idle"
    ERROR = "error"
    SHUTDOWN = "shutdown"


class MessageType(Enum):
    """Message types for inter-agent communication"""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    COORDINATION = "coordination"
    EMERGENCY = "emergency"


@dataclass
class Message:
    """Inter-agent message structure"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str = ""
    receiver_id: str = ""
    message_type: MessageType = MessageType.NOTIFICATION
    topic: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    priority: int = 1  # 1=low, 5=high
    requires_response: bool = False
    correlation_id: Optional[str] = None


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the multi-agent system
    """
    
    def __init__(self, agent_id: str, agent_type: str, config: Dict[str, Any] = None):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.config = config or {}
        self.status = AgentStatus.INITIALIZING
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        
        # Communication
        self.message_queue = asyncio.Queue()
        self.subscriptions: Dict[str, List[Callable]] = {}
        self.known_agents: Dict[str, str] = {}  # agent_id -> agent_type
        
        # Performance metrics
        self.metrics = {
            "messages_sent": 0,
            "messages_received": 0,
            "tasks_completed": 0,
            "errors": 0,
            "uptime": 0
        }
        
        # Internal state
        self.is_running = False
        self.tasks: List[asyncio.Task] = []
        
        logger.info(f"🤖 Agent {self.agent_id} ({self.agent_type}) initialized")
    
    async def initialize(self) -> None:
        """Initialize the agent"""
        try:
            await self._setup()
            self.status = AgentStatus.ACTIVE
            self.is_running = True
            
            # Start message processing
            message_task = asyncio.create_task(self._process_messages())
            self.tasks.append(message_task)
            
            # Start main agent loop
            main_task = asyncio.create_task(self._main_loop())
            self.tasks.append(main_task)
            
            logger.info(f"✅ Agent {self.agent_id} initialized successfully")
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            logger.error(f"❌ Failed to initialize agent {self.agent_id}: {e}")
            raise
    
    async def shutdown(self) -> None:
        """Shutdown the agent gracefully"""
        logger.info(f"🛑 Shutting down agent {self.agent_id}")
        self.is_running = False
        self.status = AgentStatus.SHUTDOWN
        
        # Cancel all tasks
        for task in self.tasks:
            task.cancel()
        
        # Wait for tasks to complete
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
        
        await self._cleanup()
        logger.info(f"✅ Agent {self.agent_id} shutdown complete")
    
    async def send_message(self, message: Message) -> None:
        """Send a message to another agent"""
        message.sender_id = self.agent_id
        message.timestamp = datetime.now()
        
        # Add to metrics
        self.metrics["messages_sent"] += 1
        self.last_activity = datetime.now()
        
        # Delegate to coordinator for actual sending
        await self._send_to_coordinator(message)
        
        logger.debug(f"📤 Agent {self.agent_id} sent message to {message.receiver_id}")
    
    async def receive_message(self, message: Message) -> None:
        """Receive a message from another agent"""
        await self.message_queue.put(message)
        self.metrics["messages_received"] += 1
        self.last_activity = datetime.now()
        
        logger.debug(f"📥 Agent {self.agent_id} received message from {message.sender_id}")
    
    def subscribe(self, topic: str, callback: Callable[[Message], None]) -> None:
        """Subscribe to a topic for notifications"""
        if topic not in self.subscriptions:
            self.subscriptions[topic] = []
        self.subscriptions[topic].append(callback)
        
        logger.debug(f"🔔 Agent {self.agent_id} subscribed to topic '{topic}'")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status and metrics"""
        uptime = (datetime.now() - self.created_at).total_seconds()
        self.metrics["uptime"] = uptime
        
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "metrics": self.metrics.copy(),
            "message_queue_size": self.message_queue.qsize(),
            "subscriptions": list(self.subscriptions.keys())
        }
    
    @abstractmethod
    async def _setup(self) -> None:
        """Setup method to be implemented by subclasses"""
        pass
    
    @abstractmethod
    async def _main_loop(self) -> None:
        """Main agent logic loop to be implemented by subclasses"""
        pass
    
    @abstractmethod
    async def _handle_message(self, message: Message) -> Optional[Message]:
        """Handle incoming messages - to be implemented by subclasses"""
        pass
    
    async def _cleanup(self) -> None:
        """Cleanup method - can be overridden by subclasses"""
        pass
    
    async def _process_messages(self) -> None:
        """Process incoming messages"""
        while self.is_running:
            try:
                # Wait for message with timeout
                message = await asyncio.wait_for(
                    self.message_queue.get(),
                    timeout=1.0
                )
                
                # Handle the message
                response = await self._handle_message(message)
                
                # Send response if required and provided
                if message.requires_response and response:
                    response.receiver_id = message.sender_id
                    response.correlation_id = message.id
                    await self.send_message(response)
                
                # Notify subscribers
                if message.topic in self.subscriptions:
                    for callback in self.subscriptions[message.topic]:
                        try:
                            await callback(message)
                        except Exception as e:
                            logger.error(f"Error in subscription callback: {e}")
                
                self.metrics["tasks_completed"] += 1
                
            except asyncio.TimeoutError:
                # No message received, continue
                continue
            except Exception as e:
                self.metrics["errors"] += 1
                logger.error(f"Error processing message in agent {self.agent_id}: {e}")
    
    async def _send_to_coordinator(self, message: Message) -> None:
        """Send message through the coordinator - to be set by coordinator"""
        # This will be set by the coordinator when the agent is registered
        if hasattr(self, '_coordinator_send'):
            await self._coordinator_send(message)
        else:
            logger.warning(f"No coordinator send method set for agent {self.agent_id}")
    
    def set_coordinator_send(self, send_method: Callable[[Message], None]) -> None:
        """Set the coordinator send method"""
        self._coordinator_send = send_method