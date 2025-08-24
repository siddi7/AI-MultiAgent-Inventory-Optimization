"""
Inventory Monitor Agent
Real-time inventory monitoring with automated reorder point optimization
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from loguru import logger

from .base_agent import BaseAgent, Message, MessageType
from ..utils.config import settings


@dataclass
class InventoryItem:
    """Inventory item data structure"""
    product_id: int
    store_id: int
    current_stock: int
    reorder_point: int
    max_stock: int
    supplier_lead_time: int
    last_updated: datetime
    stockout_frequency: int
    warehouse_capacity: int
    order_fulfillment_time: int
    expiry_date: Optional[datetime] = None


@dataclass
class ReorderRecommendation:
    """Reorder recommendation data structure"""
    product_id: int
    store_id: int
    current_stock: int
    recommended_order_quantity: int
    urgency_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    reason: str
    expected_delivery: datetime
    cost_estimate: float
    supplier_id: Optional[int] = None


class InventoryMonitorAgent(BaseAgent):
    """
    Agent responsible for monitoring inventory levels and optimizing reorder points
    """
    
    def __init__(self, agent_id: str, config: Dict[str, Any] = None):
        super().__init__(agent_id, "inventory_monitor", config)
        
        # Configuration
        self.store_id = config.get('store_id', 1)
        self.reorder_threshold_days = config.get('reorder_threshold', settings.REORDER_THRESHOLD_DAYS)
        self.safety_stock_multiplier = settings.SAFETY_STOCK_MULTIPLIER
        self.capacity_utilization_max = settings.MAX_INVENTORY_CAPACITY_UTILIZATION
        
        # Data storage
        self.inventory_items: Dict[int, InventoryItem] = {}
        self.reorder_recommendations: List[ReorderRecommendation] = []
        self.demand_forecasts: Dict[int, Dict] = {}
        self.supplier_info: Dict[int, Dict] = {}
        
        # Monitoring parameters
        self.monitoring_interval = 300  # 5 minutes
        self.alert_thresholds = {
            'critical_stock': 0.1,  # 10% of reorder point
            'overstock': 0.9,       # 90% of max capacity
            'expiry_warning': 7     # 7 days before expiry
        }
        
        # Performance tracking
        self.stockout_events = []
        self.reorder_history = []
        self.inventory_turnover = {}
        
        logger.info(f"📦 Inventory Monitor Agent {agent_id} created for store {self.store_id}")
    
    async def _setup(self) -> None:
        """Setup the inventory monitor agent"""
        # Load inventory data
        await self._load_inventory_data()
        
        # Subscribe to relevant topics
        self.subscribe("forecast_update", self._handle_forecast_update)
        self.subscribe("new_sales", self._handle_sales_update)
        self.subscribe("supplier_update", self._handle_supplier_update)
        self.subscribe("inventory_query", self._handle_inventory_query)
        self.subscribe("reorder_approval", self._handle_reorder_approval)
        self.subscribe("inventory_balance", self._handle_inventory_balance)
        
        logger.info(f"📦 Inventory Monitor Agent {self.agent_id} setup complete")
    
    async def _main_loop(self) -> None:
        """Main loop for inventory monitoring"""
        while self.is_running:
            try:
                # Monitor inventory levels
                await self._monitor_inventory_levels()
                
                # Update reorder points
                await self._update_reorder_points()
                
                # Generate reorder recommendations
                await self._generate_reorder_recommendations()
                
                # Check for expiring items
                await self._check_expiring_items()
                
                # Send alerts if needed
                await self._send_alerts()
                
                # Update performance metrics
                await self._update_performance_metrics()
                
                # Wait before next check
                await asyncio.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Error in inventory monitor main loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    async def _handle_message(self, message: Message) -> Optional[Message]:
        """Handle incoming messages"""
        try:
            if message.topic == "inventory_query":
                return await self._process_inventory_query(message)
            elif message.topic == "stock_update":
                await self._process_stock_update(message)
            elif message.topic == "reorder_request":
                return await self._process_reorder_request(message)
            elif message.topic == "capacity_query":
                return await self._process_capacity_query(message)
            elif message.topic == "forecast_update":
                await self._process_forecast_update(message)
                
        except Exception as e:
            logger.error(f"Error handling message in inventory monitor: {e}")
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
        
        return None
    
    async def _load_inventory_data(self) -> None:
        """Load inventory data for the store"""
        try:
            # Load from CSV file
            data_path = "data/inventory_monitoring.csv"
            inventory_df = pd.read_csv(data_path)
            
            # Filter data for this store
            store_data = inventory_df[inventory_df['Store ID'] == self.store_id]
            
            # Convert to inventory items
            for _, row in store_data.iterrows():
                expiry_date = None
                if pd.notna(row['Expiry Date']):
                    expiry_date = pd.to_datetime(row['Expiry Date'])
                
                item = InventoryItem(
                    product_id=int(row['Product ID']),
                    store_id=int(row['Store ID']),
                    current_stock=int(row['Stock Levels']),
                    reorder_point=int(row['Reorder Point']),
                    max_stock=int(row['Warehouse Capacity']),
                    supplier_lead_time=int(row['Supplier Lead Time (days)']),
                    last_updated=datetime.now(),
                    stockout_frequency=int(row['Stockout Frequency']),
                    warehouse_capacity=int(row['Warehouse Capacity']),
                    order_fulfillment_time=int(row['Order Fulfillment Time (days)']),
                    expiry_date=expiry_date
                )
                
                self.inventory_items[item.product_id] = item
            
            logger.info(f"📊 Loaded {len(self.inventory_items)} inventory items for store {self.store_id}")
            
        except Exception as e:
            logger.error(f"Error loading inventory data: {e}")
            # Initialize with empty inventory
            self.inventory_items = {}
    
    async def _monitor_inventory_levels(self) -> None:
        """Monitor current inventory levels and identify issues"""
        try:
            critical_items = []
            low_stock_items = []
            overstock_items = []
            
            for product_id, item in self.inventory_items.items():
                # Check for critical stock levels
                if item.current_stock <= item.reorder_point * self.alert_thresholds['critical_stock']:
                    critical_items.append(item)
                    logger.warning(f"🚨 CRITICAL STOCK: Product {product_id} at store {self.store_id}")
                
                # Check for low stock
                elif item.current_stock <= item.reorder_point:
                    low_stock_items.append(item)
                    logger.info(f"⚠️ LOW STOCK: Product {product_id} at store {self.store_id}")
                
                # Check for overstock
                elif item.current_stock >= item.max_stock * self.alert_thresholds['overstock']:
                    overstock_items.append(item)
                    logger.info(f"📈 OVERSTOCK: Product {product_id} at store {self.store_id}")
            
            # Store alerts for reporting
            if critical_items or low_stock_items or overstock_items:
                alert_data = {
                    "store_id": self.store_id,
                    "timestamp": datetime.now().isoformat(),
                    "critical_items": len(critical_items),
                    "low_stock_items": len(low_stock_items),
                    "overstock_items": len(overstock_items),
                    "details": {
                        "critical": [item.product_id for item in critical_items],
                        "low_stock": [item.product_id for item in low_stock_items],
                        "overstock": [item.product_id for item in overstock_items]
                    }
                }
                
                # Send alert message
                await self._send_inventory_alert(alert_data)
            
        except Exception as e:
            logger.error(f"Error monitoring inventory levels: {e}")
    
    async def _update_reorder_points(self) -> None:
        """Update reorder points based on demand forecasts and lead times"""
        try:
            for product_id, item in self.inventory_items.items():
                if product_id in self.demand_forecasts:
                    forecast_data = self.demand_forecasts[product_id]
                    
                    # Calculate average daily demand from forecast
                    daily_forecasts = forecast_data.get('daily_forecasts', [])
                    if daily_forecasts:
                        avg_daily_demand = np.mean([f['forecast'] for f in daily_forecasts[:7]])
                        
                        # Calculate new reorder point
                        # Reorder Point = (Lead Time * Average Daily Demand) + Safety Stock
                        lead_time_demand = item.supplier_lead_time * avg_daily_demand
                        safety_stock = avg_daily_demand * self.safety_stock_multiplier
                        new_reorder_point = int(lead_time_demand + safety_stock)
                        
                        # Update if significantly different
                        if abs(new_reorder_point - item.reorder_point) > (item.reorder_point * 0.2):
                            old_reorder_point = item.reorder_point
                            item.reorder_point = max(1, new_reorder_point)
                            item.last_updated = datetime.now()
                            
                            logger.info(f"📊 Updated reorder point for product {product_id}: {old_reorder_point} → {item.reorder_point}")
            
        except Exception as e:
            logger.error(f"Error updating reorder points: {e}")
    
    async def _generate_reorder_recommendations(self) -> None:
        """Generate intelligent reorder recommendations"""
        try:
            self.reorder_recommendations.clear()
            
            for product_id, item in self.inventory_items.items():
                if item.current_stock <= item.reorder_point:
                    recommendation = await self._calculate_reorder_recommendation(item)
                    if recommendation:
                        self.reorder_recommendations.append(recommendation)
            
            if self.reorder_recommendations:
                logger.info(f"📝 Generated {len(self.reorder_recommendations)} reorder recommendations")
                await self._send_reorder_recommendations()
            
        except Exception as e:
            logger.error(f"Error generating reorder recommendations: {e}")
    
    async def _calculate_reorder_recommendation(self, item: InventoryItem) -> Optional[ReorderRecommendation]:
        """Calculate optimal reorder quantity and urgency"""
        try:
            # Get demand forecast
            forecast_data = self.demand_forecasts.get(item.product_id, {})
            avg_daily_demand = 10  # Default fallback
            
            if forecast_data and 'daily_forecasts' in forecast_data:
                daily_forecasts = forecast_data['daily_forecasts'][:30]  # Next 30 days
                avg_daily_demand = np.mean([f['forecast'] for f in daily_forecasts])
            
            # Calculate Economic Order Quantity (EOQ) simplified
            annual_demand = avg_daily_demand * 365
            holding_cost_per_unit = 2.0  # Estimated
            order_cost = 50.0  # Estimated
            
            if annual_demand > 0 and holding_cost_per_unit > 0:
                eoq = np.sqrt((2 * annual_demand * order_cost) / holding_cost_per_unit)
            else:
                eoq = avg_daily_demand * 30  # 30 days supply
            
            # Adjust for current stock and capacity
            order_quantity = min(
                int(eoq),
                item.max_stock - item.current_stock,
                int(avg_daily_demand * 60)  # Max 60 days supply
            )
            
            if order_quantity <= 0:
                return None
            
            # Determine urgency level
            days_of_stock = item.current_stock / max(avg_daily_demand, 1)
            
            if days_of_stock <= 1:
                urgency = "CRITICAL"
            elif days_of_stock <= 3:
                urgency = "HIGH"
            elif days_of_stock <= 7:
                urgency = "MEDIUM"
            else:
                urgency = "LOW"
            
            # Calculate expected delivery date
            expected_delivery = datetime.now() + timedelta(days=item.supplier_lead_time)
            
            # Estimate cost
            estimated_unit_cost = 25.0  # Default cost per unit
            cost_estimate = order_quantity * estimated_unit_cost
            
            # Determine reason
            reason = f"Stock level ({item.current_stock}) below reorder point ({item.reorder_point}). "
            reason += f"Estimated {days_of_stock:.1f} days of stock remaining."
            
            return ReorderRecommendation(
                product_id=item.product_id,
                store_id=item.store_id,
                current_stock=item.current_stock,
                recommended_order_quantity=order_quantity,
                urgency_level=urgency,
                reason=reason,
                expected_delivery=expected_delivery,
                cost_estimate=cost_estimate
            )
            
        except Exception as e:
            logger.error(f"Error calculating reorder recommendation for product {item.product_id}: {e}")
            return None
    
    async def _check_expiring_items(self) -> None:
        """Check for items approaching expiry"""
        try:
            expiring_items = []
            current_date = datetime.now().date()
            
            for product_id, item in self.inventory_items.items():
                if item.expiry_date:
                    days_to_expiry = (item.expiry_date.date() - current_date).days
                    
                    if days_to_expiry <= self.alert_thresholds['expiry_warning']:
                        expiring_items.append({
                            'product_id': product_id,
                            'store_id': item.store_id,
                            'current_stock': item.current_stock,
                            'expiry_date': item.expiry_date.isoformat(),
                            'days_to_expiry': days_to_expiry
                        })
            
            if expiring_items:
                logger.warning(f"⏰ {len(expiring_items)} items expiring soon at store {self.store_id}")
                await self._send_expiry_alert(expiring_items)
            
        except Exception as e:
            logger.error(f"Error checking expiring items: {e}")
    
    async def _send_alerts(self) -> None:
        """Send various alerts based on inventory status"""
        # This method coordinates all alert sending
        pass
    
    async def _send_inventory_alert(self, alert_data: Dict[str, Any]) -> None:
        """Send inventory level alert"""
        alert_message = Message(
            sender_id=self.agent_id,
            message_type=MessageType.NOTIFICATION,
            topic="inventory_alert",
            payload=alert_data,
            priority=3 if alert_data['critical_items'] > 0 else 2
        )
        
        # Broadcast to coordinator and other interested agents
        await self.send_message(alert_message)
    
    async def _send_reorder_recommendations(self) -> None:
        """Send reorder recommendations to supplier agents"""
        recommendations_data = {
            "store_id": self.store_id,
            "timestamp": datetime.now().isoformat(),
            "recommendations": [
                {
                    "product_id": rec.product_id,
                    "current_stock": rec.current_stock,
                    "recommended_quantity": rec.recommended_order_quantity,
                    "urgency": rec.urgency_level,
                    "reason": rec.reason,
                    "expected_delivery": rec.expected_delivery.isoformat(),
                    "cost_estimate": rec.cost_estimate
                }
                for rec in self.reorder_recommendations
            ]
        }
        
        reorder_message = Message(
            sender_id=self.agent_id,
            message_type=MessageType.NOTIFICATION,
            topic="reorder_recommendations",
            payload=recommendations_data,
            priority=4  # High priority for reorders
        )
        
        await self.send_message(reorder_message)
    
    async def _send_expiry_alert(self, expiring_items: List[Dict]) -> None:
        """Send expiry alert"""
        expiry_message = Message(
            sender_id=self.agent_id,
            message_type=MessageType.NOTIFICATION,
            topic="expiry_alert",
            payload={
                "store_id": self.store_id,
                "expiring_items": expiring_items,
                "timestamp": datetime.now().isoformat()
            },
            priority=3
        )
        
        await self.send_message(expiry_message)
    
    async def _update_performance_metrics(self) -> None:
        """Update inventory performance metrics"""
        try:
            total_items = len(self.inventory_items)
            low_stock_count = sum(1 for item in self.inventory_items.values() 
                                if item.current_stock <= item.reorder_point)
            
            stockout_count = sum(1 for item in self.inventory_items.values() 
                               if item.current_stock == 0)
            
            total_capacity = sum(item.max_stock for item in self.inventory_items.values())
            current_utilization = sum(item.current_stock for item in self.inventory_items.values())
            
            capacity_utilization = (current_utilization / total_capacity) if total_capacity > 0 else 0
            
            self.metrics.update({
                "total_items": total_items,
                "low_stock_items": low_stock_count,
                "stockout_items": stockout_count,
                "capacity_utilization": capacity_utilization,
                "reorder_recommendations": len(self.reorder_recommendations)
            })
            
        except Exception as e:
            logger.error(f"Error updating performance metrics: {e}")
    
    # Message handlers
    async def _handle_forecast_update(self, message: Message) -> None:
        """Handle demand forecast updates"""
        try:
            forecasts = message.payload.get('forecasts', {})
            self.demand_forecasts.update(forecasts)
            logger.info(f"📈 Updated demand forecasts for {len(forecasts)} products")
        except Exception as e:
            logger.error(f"Error handling forecast update: {e}")
    
    async def _handle_sales_update(self, message: Message) -> None:
        """Handle sales updates to adjust inventory"""
        try:
            sales_data = message.payload
            product_id = sales_data.get('product_id')
            quantity_sold = sales_data.get('quantity', 0)
            
            if product_id in self.inventory_items:
                self.inventory_items[product_id].current_stock -= quantity_sold
                self.inventory_items[product_id].last_updated = datetime.now()
                
                logger.info(f"📉 Updated stock for product {product_id}: -{quantity_sold}")
        except Exception as e:
            logger.error(f"Error handling sales update: {e}")
    
    async def _handle_supplier_update(self, message: Message) -> None:
        """Handle supplier information updates"""
        try:
            supplier_data = message.payload
            supplier_id = supplier_data.get('supplier_id')
            self.supplier_info[supplier_id] = supplier_data
            logger.info(f"📦 Updated supplier info for supplier {supplier_id}")
        except Exception as e:
            logger.error(f"Error handling supplier update: {e}")
    
    async def _handle_inventory_query(self, message: Message) -> None:
        """Handle inventory query requests"""
        # Response will be handled in _handle_message
        pass
    
    async def _handle_reorder_approval(self, message: Message) -> None:
        """Handle reorder approval notifications"""
        try:
            approval_data = message.payload
            product_id = approval_data.get('product_id')
            approved_quantity = approval_data.get('approved_quantity', 0)
            
            if product_id in self.inventory_items:
                # Add expected stock (order in transit)
                logger.info(f"✅ Reorder approved for product {product_id}: +{approved_quantity}")
                
                # Remove from recommendations
                self.reorder_recommendations = [
                    rec for rec in self.reorder_recommendations 
                    if rec.product_id != product_id
                ]
        except Exception as e:
            logger.error(f"Error handling reorder approval: {e}")
    
    async def _handle_inventory_balance(self, message: Message) -> None:
        """Handle inventory balancing requests"""
        try:
            # Respond with current inventory status for balancing
            inventory_status = {
                "store_id": self.store_id,
                "total_items": len(self.inventory_items),
                "capacity_utilization": self.metrics.get('capacity_utilization', 0),
                "excess_items": [],
                "deficit_items": []
            }
            
            # Identify excess and deficit items
            for product_id, item in self.inventory_items.items():
                if item.current_stock > item.max_stock * 0.8:
                    inventory_status["excess_items"].append({
                        "product_id": product_id,
                        "excess_quantity": item.current_stock - int(item.max_stock * 0.6)
                    })
                elif item.current_stock < item.reorder_point:
                    inventory_status["deficit_items"].append({
                        "product_id": product_id,
                        "deficit_quantity": item.reorder_point - item.current_stock
                    })
            
            response = Message(
                sender_id=self.agent_id,
                message_type=MessageType.RESPONSE,
                topic="inventory_balance_response",
                payload=inventory_status
            )
            
            await self.send_message(response)
            
        except Exception as e:
            logger.error(f"Error handling inventory balance request: {e}")
    
    # Message processors for direct message handling
    async def _process_inventory_query(self, message: Message) -> Message:
        """Process inventory query and return current status"""
        try:
            query_params = message.payload
            product_id = query_params.get('product_id')
            
            if product_id and product_id in self.inventory_items:
                item = self.inventory_items[product_id]
                response_data = {
                    "product_id": product_id,
                    "store_id": self.store_id,
                    "current_stock": item.current_stock,
                    "reorder_point": item.reorder_point,
                    "max_stock": item.max_stock,
                    "last_updated": item.last_updated.isoformat(),
                    "supplier_lead_time": item.supplier_lead_time
                }
            else:
                # Return all inventory if no specific product requested
                response_data = {
                    "store_id": self.store_id,
                    "total_items": len(self.inventory_items),
                    "inventory_summary": self.metrics,
                    "items": [
                        {
                            "product_id": item.product_id,
                            "current_stock": item.current_stock,
                            "reorder_point": item.reorder_point,
                            "max_stock": item.max_stock
                        }
                        for item in list(self.inventory_items.values())[:10]  # Limit response size
                    ]
                }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="inventory_response",
                payload=response_data
            )
            
        except Exception as e:
            logger.error(f"Error processing inventory query: {e}")
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_stock_update(self, message: Message) -> None:
        """Process stock level updates"""
        try:
            update_data = message.payload
            product_id = update_data.get('product_id')
            new_stock = update_data.get('new_stock')
            
            if product_id in self.inventory_items and new_stock is not None:
                old_stock = self.inventory_items[product_id].current_stock
                self.inventory_items[product_id].current_stock = new_stock
                self.inventory_items[product_id].last_updated = datetime.now()
                
                logger.info(f"📊 Stock updated for product {product_id}: {old_stock} → {new_stock}")
                
        except Exception as e:
            logger.error(f"Error processing stock update: {e}")
    
    async def _process_reorder_request(self, message: Message) -> Message:
        """Process reorder request and provide recommendation"""
        try:
            request_data = message.payload
            product_id = request_data.get('product_id')
            
            if product_id in self.inventory_items:
                item = self.inventory_items[product_id]
                recommendation = await self._calculate_reorder_recommendation(item)
                
                if recommendation:
                    response_data = {
                        "product_id": product_id,
                        "current_stock": recommendation.current_stock,
                        "recommended_quantity": recommendation.recommended_order_quantity,
                        "urgency": recommendation.urgency_level,
                        "reason": recommendation.reason,
                        "cost_estimate": recommendation.cost_estimate,
                        "expected_delivery": recommendation.expected_delivery.isoformat()
                    }
                else:
                    response_data = {
                        "product_id": product_id,
                        "message": "No reorder needed at this time"
                    }
            else:
                response_data = {
                    "error": f"Product {product_id} not found in inventory"
                }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="reorder_response",
                payload=response_data
            )
            
        except Exception as e:
            logger.error(f"Error processing reorder request: {e}")
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_capacity_query(self, message: Message) -> Message:
        """Process warehouse capacity query"""
        try:
            total_capacity = sum(item.max_stock for item in self.inventory_items.values())
            current_utilization = sum(item.current_stock for item in self.inventory_items.values())
            
            capacity_data = {
                "store_id": self.store_id,
                "total_capacity": total_capacity,
                "current_utilization": current_utilization,
                "utilization_percentage": (current_utilization / total_capacity * 100) if total_capacity > 0 else 0,
                "available_capacity": total_capacity - current_utilization,
                "items_count": len(self.inventory_items)
            }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="capacity_response",
                payload=capacity_data
            )
            
        except Exception as e:
            logger.error(f"Error processing capacity query: {e}")
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_forecast_update(self, message: Message) -> None:
        """Process forecast updates from demand forecast agent"""
        await self._handle_forecast_update(message)