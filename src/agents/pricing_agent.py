"""
Pricing Agent - Dynamic pricing optimization with competitor analysis
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from sklearn.ensemble import RandomForestRegressor
from loguru import logger

from .base_agent import BaseAgent, Message, MessageType


@dataclass
class PricingStrategy:
    product_id: int
    current_price: float
    recommended_price: float
    strategy_type: str
    confidence_score: float
    reason: str


class PricingAgent(BaseAgent):
    """Agent for dynamic pricing optimization"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any] = None):
        super().__init__(agent_id, "pricing", config)
        
        self.current_prices: Dict[int, float] = {}
        self.competitor_prices: Dict[int, float] = {}
        self.demand_forecasts: Dict[int, Dict] = {}
        self.price_elasticities: Dict[int, float] = {}
        self.pricing_strategies: Dict[int, PricingStrategy] = {}
        
        self.elasticity_model = RandomForestRegressor(n_estimators=50, random_state=42)
        self.price_update_interval = 3600
        
        logger.info(f"💰 Pricing Agent {agent_id} created")
    
    async def _setup(self) -> None:
        await self._load_pricing_data()
        self.subscribe("forecast_update", self._handle_forecast_update)
        self.subscribe("pricing_query", self._handle_pricing_query)
        logger.info(f"💰 Pricing Agent {self.agent_id} setup complete")
    
    async def _main_loop(self) -> None:
        while self.is_running:
            try:
                await self._update_price_elasticities()
                await self._generate_pricing_strategies()
                await self._optimize_prices()
                await self._broadcast_pricing_updates()
                await asyncio.sleep(self.price_update_interval)
            except Exception as e:
                logger.error(f"Error in pricing main loop: {e}")
                await asyncio.sleep(300)
    
    async def _handle_message(self, message: Message) -> Optional[Message]:
        try:
            if message.topic == "pricing_query":
                return await self._process_pricing_query(message)
            elif message.topic == "price_update_request":
                return await self._process_price_update_request(message)
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            return Message(message_type=MessageType.RESPONSE, topic="error", payload={"error": str(e)})
        return None
    
    async def _load_pricing_data(self) -> None:
        try:
            data_path = "data/pricing_optimization.csv"
            pricing_df = pd.read_csv(data_path)
            
            for _, row in pricing_df.iterrows():
                product_id = int(row['Product ID'])
                self.current_prices[product_id] = float(row['Price'])
                self.competitor_prices[product_id] = float(row['Competitor Prices'])
                self.price_elasticities[product_id] = float(row['Elasticity Index'])
            
            await self._train_elasticity_model(pricing_df)
            logger.info(f"💰 Loaded pricing data for {len(self.current_prices)} products")
        except Exception as e:
            logger.error(f"Error loading pricing data: {e}")
            self.current_prices = {}
    
    async def _train_elasticity_model(self, data: pd.DataFrame) -> None:
        try:
            features = ['Price', 'Competitor Prices', 'Discounts', 'Customer Reviews']
            X = data[features].fillna(0)
            y = data['Elasticity Index'].fillna(1.0)
            self.elasticity_model.fit(X, y)
            logger.info("🤖 Elasticity model trained")
        except Exception as e:
            logger.error(f"Error training elasticity model: {e}")
    
    async def _update_price_elasticities(self) -> None:
        try:
            for product_id in self.current_prices.keys():
                current_price = self.current_prices[product_id]
                competitor_price = self.competitor_prices.get(product_id, current_price)
                
                features = [current_price, competitor_price, 0.0, 3.0]
                try:
                    elasticity = self.elasticity_model.predict([features])[0]
                    self.price_elasticities[product_id] = max(0.1, min(5.0, elasticity))
                except:
                    self.price_elasticities[product_id] = 1.0
        except Exception as e:
            logger.error(f"Error updating elasticities: {e}")
    
    async def _generate_pricing_strategies(self) -> None:
        try:
            self.pricing_strategies.clear()
            
            for product_id in self.current_prices.keys():
                strategy = await self._develop_pricing_strategy(product_id)
                if strategy:
                    self.pricing_strategies[product_id] = strategy
            
            logger.info(f"💡 Generated {len(self.pricing_strategies)} pricing strategies")
        except Exception as e:
            logger.error(f"Error generating strategies: {e}")
    
    async def _develop_pricing_strategy(self, product_id: int) -> Optional[PricingStrategy]:
        try:
            current_price = self.current_prices[product_id]
            competitor_price = self.competitor_prices.get(product_id, current_price)
            elasticity = self.price_elasticities.get(product_id, 1.0)
            
            # Simple strategy logic
            price_ratio = current_price / competitor_price if competitor_price > 0 else 1.0
            
            if price_ratio > 1.1:  # We're expensive
                strategy_type = "COMPETITIVE"
                recommended_price = competitor_price * 0.98
                reason = "Price reduction to match competition"
            elif elasticity > 1.5:  # High elasticity - demand sensitive
                strategy_type = "DISCOUNT"
                recommended_price = current_price * 0.95
                reason = "Price reduction to stimulate demand"
            elif elasticity < 0.8:  # Low elasticity - demand insensitive
                strategy_type = "PREMIUM"
                recommended_price = current_price * 1.05
                reason = "Price increase due to low demand sensitivity"
            else:
                strategy_type = "MAINTAIN"
                recommended_price = current_price
                reason = "Price maintained at current level"
            
            confidence_score = 0.8 if abs(recommended_price - current_price) / current_price < 0.1 else 0.6
            
            return PricingStrategy(
                product_id=product_id,
                current_price=current_price,
                recommended_price=round(recommended_price, 2),
                strategy_type=strategy_type,
                confidence_score=confidence_score,
                reason=reason
            )
        except Exception as e:
            logger.error(f"Error developing strategy for product {product_id}: {e}")
            return None
    
    async def _optimize_prices(self) -> None:
        try:
            price_updates = []
            
            for product_id, strategy in self.pricing_strategies.items():
                price_change = abs(strategy.recommended_price - strategy.current_price) / strategy.current_price
                
                if price_change >= 0.02 and strategy.confidence_score >= 0.6:
                    old_price = self.current_prices[product_id]
                    self.current_prices[product_id] = strategy.recommended_price
                    
                    price_updates.append({
                        'product_id': product_id,
                        'old_price': old_price,
                        'new_price': strategy.recommended_price,
                        'strategy': strategy.strategy_type
                    })
                    
                    logger.info(f"💰 Price updated for product {product_id}: ${old_price:.2f} → ${strategy.recommended_price:.2f}")
            
            if price_updates:
                await self._notify_price_updates(price_updates)
        except Exception as e:
            logger.error(f"Error optimizing prices: {e}")
    
    async def _broadcast_pricing_updates(self) -> None:
        try:
            if self.pricing_strategies:
                update_data = {
                    "timestamp": datetime.now().isoformat(),
                    "total_products": len(self.pricing_strategies),
                    "strategies": [
                        {
                            "product_id": s.product_id,
                            "current_price": s.current_price,
                            "recommended_price": s.recommended_price,
                            "strategy_type": s.strategy_type,
                            "confidence": s.confidence_score
                        }
                        for s in self.pricing_strategies.values()
                    ]
                }
                
                message = Message(
                    sender_id=self.agent_id,
                    message_type=MessageType.NOTIFICATION,
                    topic="pricing_update",
                    payload=update_data
                )
                await self.send_message(message)
        except Exception as e:
            logger.error(f"Error broadcasting updates: {e}")
    
    async def _notify_price_updates(self, price_updates: List[Dict]) -> None:
        try:
            notification = Message(
                sender_id=self.agent_id,
                message_type=MessageType.NOTIFICATION,
                topic="price_change_notification",
                payload={
                    "timestamp": datetime.now().isoformat(),
                    "price_changes": price_updates
                },
                priority=3
            )
            await self.send_message(notification)
        except Exception as e:
            logger.error(f"Error notifying price updates: {e}")
    
    async def _handle_forecast_update(self, message: Message) -> None:
        try:
            forecasts = message.payload.get('forecasts', {})
            self.demand_forecasts.update(forecasts)
            logger.info(f"📈 Updated demand forecasts for pricing")
        except Exception as e:
            logger.error(f"Error handling forecast update: {e}")
    
    async def _handle_pricing_query(self, message: Message) -> None:
        pass  # Handled in _handle_message
    
    async def _process_pricing_query(self, message: Message) -> Message:
        try:
            query_params = message.payload
            product_id = query_params.get('product_id')
            
            if product_id and product_id in self.current_prices:
                strategy = self.pricing_strategies.get(product_id)
                response_data = {
                    "product_id": product_id,
                    "current_price": self.current_prices[product_id],
                    "competitor_price": self.competitor_prices.get(product_id),
                    "elasticity": self.price_elasticities.get(product_id),
                    "strategy": strategy.__dict__ if strategy else None
                }
            else:
                response_data = {
                    "total_products": len(self.current_prices),
                    "active_strategies": len(self.pricing_strategies)
                }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="pricing_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_price_update_request(self, message: Message) -> Message:
        try:
            request_data = message.payload
            product_id = request_data.get('product_id')
            new_price = request_data.get('new_price')
            
            if product_id and new_price and product_id in self.current_prices:
                old_price = self.current_prices[product_id]
                self.current_prices[product_id] = new_price
                
                response_data = {
                    "product_id": product_id,
                    "old_price": old_price,
                    "new_price": new_price,
                    "status": "updated"
                }
            else:
                response_data = {"error": "Invalid product or price"}
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="price_update_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )