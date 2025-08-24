"""
Supplier Agent - Managing supplier relationships and order fulfillment
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from loguru import logger

from .base_agent import BaseAgent, Message, MessageType


@dataclass
class SupplierInfo:
    supplier_id: int
    name: str
    lead_time_days: int
    reliability_score: float
    cost_per_unit: float
    capacity: int
    location: str


@dataclass
class PurchaseOrder:
    order_id: str
    product_id: int
    supplier_id: int
    quantity: int
    unit_cost: float
    order_date: datetime
    expected_delivery: datetime
    status: str
    store_id: int


class SupplierAgent(BaseAgent):
    """Agent for managing supplier relationships and procurement"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any] = None):
        super().__init__(agent_id, "supplier", config)
        
        self.supplier_id = config.get('supplier_id', 1)
        self.supplier_info = SupplierInfo(
            supplier_id=self.supplier_id,
            name=f"Supplier_{self.supplier_id}",
            lead_time_days=config.get('lead_times', {}).get('default', 7),
            reliability_score=0.95,
            cost_per_unit=25.0,
            capacity=1000,
            location="Regional Warehouse"
        )
        
        self.active_orders: Dict[str, PurchaseOrder] = {}
        self.order_history: List[PurchaseOrder] = []
        self.reorder_requests: List[Dict] = []
        
        # Performance metrics
        self.performance_metrics = {
            'total_orders': 0,
            'on_time_delivery_rate': 0.95,
            'order_accuracy_rate': 0.98,
            'avg_fulfillment_time': 6.5,
            'cost_efficiency': 0.92
        }
        
        logger.info(f"🚚 Supplier Agent {agent_id} created for supplier {self.supplier_id}")
    
    async def _setup(self) -> None:
        self.subscribe("reorder_recommendations", self._handle_reorder_requests)
        self.subscribe("supplier_query", self._handle_supplier_query)
        self.subscribe("order_status_query", self._handle_order_status_query)
        logger.info(f"🚚 Supplier Agent {self.agent_id} setup complete")
    
    async def _main_loop(self) -> None:
        while self.is_running:
            try:
                await self._process_reorder_requests()
                await self._update_order_status()
                await self._monitor_supplier_performance()
                await self._send_status_updates()
                await asyncio.sleep(300)  # Check every 5 minutes
            except Exception as e:
                logger.error(f"Error in supplier main loop: {e}")
                await asyncio.sleep(60)
    
    async def _handle_message(self, message: Message) -> Optional[Message]:
        try:
            if message.topic == "supplier_query":
                return await self._process_supplier_query(message)
            elif message.topic == "order_request":
                return await self._process_order_request(message)
            elif message.topic == "order_status_query":
                return await self._process_order_status_query(message)
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            return Message(message_type=MessageType.RESPONSE, topic="error", payload={"error": str(e)})
        return None
    
    async def _process_reorder_requests(self) -> None:
        """Process pending reorder requests"""
        try:
            for request in self.reorder_requests.copy():
                if await self._validate_order_capacity(request):
                    order = await self._create_purchase_order(request)
                    if order:
                        self.active_orders[order.order_id] = order
                        self.reorder_requests.remove(request)
                        await self._send_order_confirmation(order)
                        logger.info(f"📋 Created order {order.order_id} for product {order.product_id}")
        except Exception as e:
            logger.error(f"Error processing reorder requests: {e}")
    
    async def _validate_order_capacity(self, request: Dict) -> bool:
        """Validate if supplier can fulfill the order"""
        try:
            requested_quantity = request.get('recommended_quantity', 0)
            current_load = sum(order.quantity for order in self.active_orders.values())
            
            return (current_load + requested_quantity) <= self.supplier_info.capacity
        except Exception:
            return False
    
    async def _create_purchase_order(self, request: Dict) -> Optional[PurchaseOrder]:
        """Create a purchase order from reorder request"""
        try:
            order_id = f"PO_{self.supplier_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            order = PurchaseOrder(
                order_id=order_id,
                product_id=request['product_id'],
                supplier_id=self.supplier_id,
                quantity=request['recommended_quantity'],
                unit_cost=self.supplier_info.cost_per_unit,
                order_date=datetime.now(),
                expected_delivery=datetime.now() + timedelta(days=self.supplier_info.lead_time_days),
                status="PENDING",
                store_id=request.get('store_id', 1)
            )
            
            self.performance_metrics['total_orders'] += 1
            return order
        except Exception as e:
            logger.error(f"Error creating purchase order: {e}")
            return None
    
    async def _update_order_status(self) -> None:
        """Update status of active orders"""
        try:
            current_time = datetime.now()
            
            for order_id, order in self.active_orders.copy().items():
                if order.status == "PENDING":
                    # Simulate order processing
                    if np.random.random() < 0.3:  # 30% chance to move to processing
                        order.status = "PROCESSING"
                        logger.info(f"📦 Order {order_id} moved to processing")
                
                elif order.status == "PROCESSING":
                    # Check if ready for shipping
                    if np.random.random() < 0.4:  # 40% chance to ship
                        order.status = "SHIPPED"
                        logger.info(f"🚛 Order {order_id} shipped")
                
                elif order.status == "SHIPPED":
                    # Check if delivered
                    if current_time >= order.expected_delivery:
                        order.status = "DELIVERED"
                        self.order_history.append(order)
                        del self.active_orders[order_id]
                        await self._send_delivery_notification(order)
                        logger.info(f"✅ Order {order_id} delivered")
        except Exception as e:
            logger.error(f"Error updating order status: {e}")
    
    async def _monitor_supplier_performance(self) -> None:
        """Monitor and update supplier performance metrics"""
        try:
            if len(self.order_history) > 0:
                # Calculate on-time delivery rate
                on_time_orders = sum(1 for order in self.order_history[-50:] 
                                   if order.status == "DELIVERED")
                total_recent_orders = len(self.order_history[-50:])
                
                if total_recent_orders > 0:
                    self.performance_metrics['on_time_delivery_rate'] = on_time_orders / total_recent_orders
                
                # Update other metrics
                self.performance_metrics['avg_fulfillment_time'] = self.supplier_info.lead_time_days
                
                # Simulate performance variations
                self.performance_metrics['order_accuracy_rate'] = min(1.0, 
                    self.performance_metrics['order_accuracy_rate'] + np.random.normal(0, 0.01))
        except Exception as e:
            logger.error(f"Error monitoring performance: {e}")
    
    async def _send_status_updates(self) -> None:
        """Send supplier status updates"""
        try:
            status_data = {
                "supplier_id": self.supplier_id,
                "timestamp": datetime.now().isoformat(),
                "active_orders": len(self.active_orders),
                "pending_requests": len(self.reorder_requests),
                "performance": self.performance_metrics.copy(),
                "capacity_utilization": sum(order.quantity for order in self.active_orders.values()) / self.supplier_info.capacity
            }
            
            status_message = Message(
                sender_id=self.agent_id,
                message_type=MessageType.NOTIFICATION,
                topic="supplier_status_update",
                payload=status_data
            )
            
            await self.send_message(status_message)
        except Exception as e:
            logger.error(f"Error sending status updates: {e}")
    
    async def _send_order_confirmation(self, order: PurchaseOrder) -> None:
        """Send order confirmation"""
        try:
            confirmation_data = {
                "order_id": order.order_id,
                "product_id": order.product_id,
                "store_id": order.store_id,
                "quantity": order.quantity,
                "expected_delivery": order.expected_delivery.isoformat(),
                "supplier_id": self.supplier_id,
                "status": "CONFIRMED"
            }
            
            confirmation_message = Message(
                sender_id=self.agent_id,
                message_type=MessageType.NOTIFICATION,
                topic="order_confirmation",
                payload=confirmation_data,
                priority=3
            )
            
            await self.send_message(confirmation_message)
        except Exception as e:
            logger.error(f"Error sending order confirmation: {e}")
    
    async def _send_delivery_notification(self, order: PurchaseOrder) -> None:
        """Send delivery notification"""
        try:
            delivery_data = {
                "order_id": order.order_id,
                "product_id": order.product_id,
                "store_id": order.store_id,
                "quantity": order.quantity,
                "delivered_date": datetime.now().isoformat(),
                "supplier_id": self.supplier_id
            }
            
            delivery_message = Message(
                sender_id=self.agent_id,
                message_type=MessageType.NOTIFICATION,
                topic="delivery_notification",
                payload=delivery_data,
                priority=4
            )
            
            await self.send_message(delivery_message)
        except Exception as e:
            logger.error(f"Error sending delivery notification: {e}")
    
    # Message handlers
    async def _handle_reorder_requests(self, message: Message) -> None:
        """Handle reorder recommendations from inventory agents"""
        try:
            recommendations = message.payload.get('recommendations', [])
            for rec in recommendations:
                if rec['urgency'] in ['HIGH', 'CRITICAL']:
                    self.reorder_requests.append(rec)
            logger.info(f"📥 Received {len(recommendations)} reorder recommendations")
        except Exception as e:
            logger.error(f"Error handling reorder requests: {e}")
    
    async def _handle_supplier_query(self, message: Message) -> None:
        pass  # Handled in _handle_message
    
    async def _handle_order_status_query(self, message: Message) -> None:
        pass  # Handled in _handle_message
    
    # Message processors
    async def _process_supplier_query(self, message: Message) -> Message:
        """Process supplier information query"""
        try:
            response_data = {
                "supplier_id": self.supplier_id,
                "supplier_info": {
                    "name": self.supplier_info.name,
                    "lead_time_days": self.supplier_info.lead_time_days,
                    "reliability_score": self.supplier_info.reliability_score,
                    "capacity": self.supplier_info.capacity,
                    "location": self.supplier_info.location
                },
                "performance": self.performance_metrics,
                "active_orders": len(self.active_orders),
                "capacity_available": self.supplier_info.capacity - sum(order.quantity for order in self.active_orders.values())
            }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="supplier_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_order_request(self, message: Message) -> Message:
        """Process direct order request"""
        try:
            request_data = message.payload
            
            if await self._validate_order_capacity(request_data):
                order = await self._create_purchase_order(request_data)
                if order:
                    self.active_orders[order.order_id] = order
                    response_data = {
                        "order_id": order.order_id,
                        "status": "ACCEPTED",
                        "expected_delivery": order.expected_delivery.isoformat()
                    }
                else:
                    response_data = {"status": "REJECTED", "reason": "Unable to create order"}
            else:
                response_data = {"status": "REJECTED", "reason": "Insufficient capacity"}
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="order_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_order_status_query(self, message: Message) -> Message:
        """Process order status query"""
        try:
            query_params = message.payload
            order_id = query_params.get('order_id')
            
            if order_id and order_id in self.active_orders:
                order = self.active_orders[order_id]
                response_data = {
                    "order_id": order_id,
                    "status": order.status,
                    "product_id": order.product_id,
                    "quantity": order.quantity,
                    "expected_delivery": order.expected_delivery.isoformat(),
                    "order_date": order.order_date.isoformat()
                }
            else:
                response_data = {
                    "active_orders": [
                        {
                            "order_id": order.order_id,
                            "product_id": order.product_id,
                            "status": order.status,
                            "expected_delivery": order.expected_delivery.isoformat()
                        }
                        for order in self.active_orders.values()
                    ]
                }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="order_status_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )