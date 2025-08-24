"""
Customer Agent - Customer behavior analysis and feedback processing
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from textblob import TextBlob
from loguru import logger

from .base_agent import BaseAgent, Message, MessageType


@dataclass
class CustomerSegment:
    segment_id: str
    name: str
    price_sensitivity: float
    loyalty_score: float
    avg_order_value: float
    purchase_frequency: int
    preferences: List[str]


@dataclass
class CustomerFeedback:
    feedback_id: str
    product_id: int
    customer_segment: str
    rating: float
    comment: str
    sentiment: str
    timestamp: datetime
    purchase_intent: float


class CustomerAgent(BaseAgent):
    """Agent for analyzing customer behavior and processing feedback"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any] = None):
        super().__init__(agent_id, "customer", config)
        
        self.sentiment_analysis_enabled = config.get('sentiment_analysis', True)
        self.behavior_tracking_enabled = config.get('behavior_tracking', True)
        
        # Customer segments
        self.customer_segments = {
            'budget': CustomerSegment('budget', 'Budget Conscious', 2.5, 0.6, 45.0, 15, ['discount', 'value']),
            'regular': CustomerSegment('regular', 'Regular Customers', 1.8, 0.75, 75.0, 25, ['quality', 'convenience']),
            'premium': CustomerSegment('premium', 'Premium Customers', 0.8, 0.9, 120.0, 35, ['quality', 'brand', 'service'])
        }
        
        # Data storage
        self.customer_feedback: List[CustomerFeedback] = []
        self.purchase_patterns: Dict[str, Dict] = {}
        self.satisfaction_scores: Dict[int, float] = {}
        self.demand_signals: Dict[int, Dict] = {}
        
        # Analytics
        self.sentiment_trends: Dict[str, List] = {'positive': [], 'negative': [], 'neutral': []}
        self.price_feedback: Dict[int, List] = {}
        self.product_preferences: Dict[str, List] = {}
        
        logger.info(f"👥 Customer Agent {agent_id} created")
    
    async def _setup(self) -> None:
        await self._initialize_customer_data()
        self.subscribe("price_change_notification", self._handle_price_changes)
        self.subscribe("product_launch", self._handle_product_launch)
        self.subscribe("customer_query", self._handle_customer_query)
        logger.info(f"👥 Customer Agent {self.agent_id} setup complete")
    
    async def _main_loop(self) -> None:
        while self.is_running:
            try:
                await self._generate_customer_feedback()
                await self._analyze_sentiment_trends()
                await self._track_purchase_patterns()
                await self._generate_demand_signals()
                await self._send_customer_insights()
                await asyncio.sleep(1800)  # Run every 30 minutes
            except Exception as e:
                logger.error(f"Error in customer main loop: {e}")
                await asyncio.sleep(300)
    
    async def _handle_message(self, message: Message) -> Optional[Message]:
        try:
            if message.topic == "customer_query":
                return await self._process_customer_query(message)
            elif message.topic == "satisfaction_query":
                return await self._process_satisfaction_query(message)
            elif message.topic == "segment_analysis_request":
                return await self._process_segment_analysis_request(message)
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            return Message(message_type=MessageType.RESPONSE, topic="error", payload={"error": str(e)})
        return None
    
    async def _initialize_customer_data(self) -> None:
        """Initialize customer data and patterns"""
        try:
            # Simulate initial customer satisfaction scores
            for product_id in range(1000, 1050):
                self.satisfaction_scores[product_id] = np.random.normal(3.5, 0.8)
                self.satisfaction_scores[product_id] = max(1.0, min(5.0, self.satisfaction_scores[product_id]))
            
            # Initialize purchase patterns for each segment
            for segment_id, segment in self.customer_segments.items():
                self.purchase_patterns[segment_id] = {
                    'avg_monthly_purchases': segment.purchase_frequency,
                    'seasonal_factor': 1.0,
                    'trend': 'stable',
                    'last_updated': datetime.now()
                }
            
            logger.info("👥 Customer data initialized")
        except Exception as e:
            logger.error(f"Error initializing customer data: {e}")
    
    async def _generate_customer_feedback(self) -> None:
        """Generate simulated customer feedback"""
        try:
            # Generate 5-10 feedback items per cycle
            num_feedback = np.random.randint(5, 11)
            
            for _ in range(num_feedback):
                feedback = await self._create_random_feedback()
                if feedback:
                    self.customer_feedback.append(feedback)
            
            # Keep only recent feedback (last 1000 items)
            if len(self.customer_feedback) > 1000:
                self.customer_feedback = self.customer_feedback[-1000:]
            
            logger.info(f"📝 Generated {num_feedback} customer feedback items")
        except Exception as e:
            logger.error(f"Error generating customer feedback: {e}")
    
    async def _create_random_feedback(self) -> Optional[CustomerFeedback]:
        """Create a random customer feedback item"""
        try:
            product_id = np.random.randint(1000, 1050)
            segment = np.random.choice(list(self.customer_segments.keys()))
            rating = np.random.normal(3.5, 1.0)
            rating = max(1.0, min(5.0, rating))
            
            # Generate comment based on rating
            if rating >= 4.0:
                comments = [
                    "Great product, very satisfied!",
                    "Excellent quality and value.",
                    "Would definitely recommend.",
                    "Perfect for my needs.",
                    "Outstanding customer service."
                ]
                sentiment = "positive"
            elif rating >= 3.0:
                comments = [
                    "Good product overall.",
                    "Meets expectations.",
                    "Decent quality for the price.",
                    "Satisfactory experience.",
                    "Could be better but acceptable."
                ]
                sentiment = "neutral"
            else:
                comments = [
                    "Disappointed with the quality.",
                    "Not worth the price.",
                    "Poor customer service.",
                    "Would not buy again.",
                    "Below expectations."
                ]
                sentiment = "negative"
            
            comment = np.random.choice(comments)
            
            # Calculate purchase intent based on rating and segment
            segment_info = self.customer_segments[segment]
            base_intent = (rating - 1) / 4  # Normalize to 0-1
            intent_modifier = segment_info.loyalty_score
            purchase_intent = min(1.0, base_intent * intent_modifier)
            
            feedback_id = f"FB_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{np.random.randint(1000, 9999)}"
            
            return CustomerFeedback(
                feedback_id=feedback_id,
                product_id=product_id,
                customer_segment=segment,
                rating=round(rating, 1),
                comment=comment,
                sentiment=sentiment,
                timestamp=datetime.now(),
                purchase_intent=round(purchase_intent, 2)
            )
        except Exception as e:
            logger.error(f"Error creating random feedback: {e}")
            return None
    
    async def _analyze_sentiment_trends(self) -> None:
        """Analyze sentiment trends from customer feedback"""
        try:
            # Clear old trends
            for sentiment in self.sentiment_trends:
                self.sentiment_trends[sentiment] = []
            
            # Analyze recent feedback (last 100 items)
            recent_feedback = self.customer_feedback[-100:] if len(self.customer_feedback) >= 100 else self.customer_feedback
            
            for feedback in recent_feedback:
                if feedback.sentiment in self.sentiment_trends:
                    self.sentiment_trends[feedback.sentiment].append({
                        'product_id': feedback.product_id,
                        'rating': feedback.rating,
                        'timestamp': feedback.timestamp.isoformat(),
                        'segment': feedback.customer_segment
                    })
            
            # Calculate sentiment distribution
            total_feedback = len(recent_feedback)
            if total_feedback > 0:
                sentiment_distribution = {
                    'positive': len(self.sentiment_trends['positive']) / total_feedback,
                    'neutral': len(self.sentiment_trends['neutral']) / total_feedback,
                    'negative': len(self.sentiment_trends['negative']) / total_feedback
                }
                
                logger.info(f"📊 Sentiment distribution: {sentiment_distribution}")
        except Exception as e:
            logger.error(f"Error analyzing sentiment trends: {e}")
    
    async def _track_purchase_patterns(self) -> None:
        """Track and update purchase patterns by segment"""
        try:
            current_month = datetime.now().month
            
            for segment_id, segment in self.customer_segments.items():
                # Simulate seasonal variations
                seasonal_factor = 1.0
                if current_month in [11, 12, 1]:  # Holiday season
                    seasonal_factor = 1.3
                elif current_month in [6, 7, 8]:  # Summer
                    seasonal_factor = 0.9
                
                # Update purchase patterns
                pattern = self.purchase_patterns[segment_id]
                pattern['seasonal_factor'] = seasonal_factor
                pattern['last_updated'] = datetime.now()
                
                # Simulate trend changes
                if np.random.random() < 0.1:  # 10% chance of trend change
                    trend_options = ['increasing', 'stable', 'decreasing']
                    pattern['trend'] = np.random.choice(trend_options)
                
                # Update preferences based on feedback
                await self._update_segment_preferences(segment_id)
        except Exception as e:
            logger.error(f"Error tracking purchase patterns: {e}")
    
    async def _update_segment_preferences(self, segment_id: str) -> None:
        """Update segment preferences based on feedback"""
        try:
            segment_feedback = [f for f in self.customer_feedback[-50:] if f.customer_segment == segment_id]
            
            if segment_feedback:
                # Analyze preferences from positive feedback
                positive_feedback = [f for f in segment_feedback if f.sentiment == 'positive']
                
                # Simple keyword extraction (in a real system, this would be more sophisticated)
                preference_keywords = []
                for feedback in positive_feedback:
                    if 'quality' in feedback.comment.lower():
                        preference_keywords.append('quality')
                    if 'price' in feedback.comment.lower() or 'value' in feedback.comment.lower():
                        preference_keywords.append('value')
                    if 'service' in feedback.comment.lower():
                        preference_keywords.append('service')
                
                if preference_keywords:
                    self.product_preferences[segment_id] = preference_keywords
        except Exception as e:
            logger.error(f"Error updating segment preferences: {e}")
    
    async def _generate_demand_signals(self) -> None:
        """Generate demand signals based on customer behavior"""
        try:
            # Analyze feedback by product
            product_signals = {}
            
            for feedback in self.customer_feedback[-100:]:
                product_id = feedback.product_id
                
                if product_id not in product_signals:
                    product_signals[product_id] = {
                        'avg_rating': 0,
                        'total_feedback': 0,
                        'sentiment_score': 0,
                        'purchase_intent': 0,
                        'demand_signal': 'neutral'
                    }
                
                signal = product_signals[product_id]
                signal['total_feedback'] += 1
                signal['avg_rating'] = ((signal['avg_rating'] * (signal['total_feedback'] - 1)) + feedback.rating) / signal['total_feedback']
                signal['purchase_intent'] = ((signal['purchase_intent'] * (signal['total_feedback'] - 1)) + feedback.purchase_intent) / signal['total_feedback']
                
                # Convert sentiment to score
                sentiment_scores = {'positive': 1, 'neutral': 0, 'negative': -1}
                sentiment_score = sentiment_scores.get(feedback.sentiment, 0)
                signal['sentiment_score'] = ((signal['sentiment_score'] * (signal['total_feedback'] - 1)) + sentiment_score) / signal['total_feedback']
            
            # Determine demand signals
            for product_id, signal in product_signals.items():
                if signal['avg_rating'] >= 4.0 and signal['sentiment_score'] >= 0.3:
                    signal['demand_signal'] = 'increasing'
                elif signal['avg_rating'] <= 2.5 and signal['sentiment_score'] <= -0.3:
                    signal['demand_signal'] = 'decreasing'
                else:
                    signal['demand_signal'] = 'stable'
            
            self.demand_signals = product_signals
            logger.info(f"📈 Generated demand signals for {len(product_signals)} products")
        except Exception as e:
            logger.error(f"Error generating demand signals: {e}")
    
    async def _send_customer_insights(self) -> None:
        """Send customer insights to other agents"""
        try:
            insights_data = {
                "timestamp": datetime.now().isoformat(),
                "sentiment_distribution": {
                    sentiment: len(items) for sentiment, items in self.sentiment_trends.items()
                },
                "top_rated_products": await self._get_top_rated_products(5),
                "low_rated_products": await self._get_low_rated_products(5),
                "segment_insights": await self._get_segment_insights(),
                "demand_signals": {str(k): v for k, v in self.demand_signals.items()},
                "total_feedback": len(self.customer_feedback)
            }
            
            insights_message = Message(
                sender_id=self.agent_id,
                message_type=MessageType.NOTIFICATION,
                topic="customer_insights",
                payload=insights_data
            )
            
            await self.send_message(insights_message)
        except Exception as e:
            logger.error(f"Error sending customer insights: {e}")
    
    async def _get_top_rated_products(self, limit: int) -> List[Dict]:
        """Get top rated products"""
        try:
            product_ratings = {}
            for feedback in self.customer_feedback[-200:]:
                if feedback.product_id not in product_ratings:
                    product_ratings[feedback.product_id] = []
                product_ratings[feedback.product_id].append(feedback.rating)
            
            # Calculate average ratings
            avg_ratings = {}
            for product_id, ratings in product_ratings.items():
                avg_ratings[product_id] = sum(ratings) / len(ratings)
            
            # Sort by rating
            sorted_products = sorted(avg_ratings.items(), key=lambda x: x[1], reverse=True)
            
            return [
                {"product_id": product_id, "avg_rating": round(rating, 2)}
                for product_id, rating in sorted_products[:limit]
            ]
        except Exception:
            return []
    
    async def _get_low_rated_products(self, limit: int) -> List[Dict]:
        """Get lowest rated products"""
        try:
            product_ratings = {}
            for feedback in self.customer_feedback[-200:]:
                if feedback.product_id not in product_ratings:
                    product_ratings[feedback.product_id] = []
                product_ratings[feedback.product_id].append(feedback.rating)
            
            # Calculate average ratings
            avg_ratings = {}
            for product_id, ratings in product_ratings.items():
                avg_ratings[product_id] = sum(ratings) / len(ratings)
            
            # Sort by rating (ascending)
            sorted_products = sorted(avg_ratings.items(), key=lambda x: x[1])
            
            return [
                {"product_id": product_id, "avg_rating": round(rating, 2)}
                for product_id, rating in sorted_products[:limit]
            ]
        except Exception:
            return []
    
    async def _get_segment_insights(self) -> Dict:
        """Get insights by customer segment"""
        try:
            segment_insights = {}
            
            for segment_id, segment in self.customer_segments.items():
                segment_feedback = [f for f in self.customer_feedback[-100:] if f.customer_segment == segment_id]
                
                if segment_feedback:
                    avg_rating = sum(f.rating for f in segment_feedback) / len(segment_feedback)
                    avg_intent = sum(f.purchase_intent for f in segment_feedback) / len(segment_feedback)
                    
                    segment_insights[segment_id] = {
                        "avg_rating": round(avg_rating, 2),
                        "avg_purchase_intent": round(avg_intent, 2),
                        "feedback_count": len(segment_feedback),
                        "purchase_pattern": self.purchase_patterns.get(segment_id, {}),
                        "preferences": self.product_preferences.get(segment_id, [])
                    }
            
            return segment_insights
        except Exception:
            return {}
    
    # Message handlers
    async def _handle_price_changes(self, message: Message) -> None:
        """Handle price change notifications"""
        try:
            price_changes = message.payload.get('price_changes', [])
            
            for change in price_changes:
                product_id = change['product_id']
                # Simulate customer reaction to price changes
                price_sensitivity = np.random.choice([0.5, 1.0, 2.0])  # Different sensitivity levels
                
                if product_id not in self.price_feedback:
                    self.price_feedback[product_id] = []
                
                self.price_feedback[product_id].append({
                    'timestamp': datetime.now().isoformat(),
                    'old_price': change['old_price'],
                    'new_price': change['new_price'],
                    'customer_reaction': 'positive' if change['new_price'] < change['old_price'] else 'negative'
                })
            
            logger.info(f"📊 Processed customer reactions to {len(price_changes)} price changes")
        except Exception as e:
            logger.error(f"Error handling price changes: {e}")
    
    async def _handle_product_launch(self, message: Message) -> None:
        """Handle new product launch notifications"""
        try:
            product_data = message.payload
            product_id = product_data.get('product_id')
            
            # Generate initial customer interest
            initial_interest = np.random.normal(3.0, 0.5)
            initial_interest = max(1.0, min(5.0, initial_interest))
            
            self.satisfaction_scores[product_id] = initial_interest
            logger.info(f"🆕 Registered new product {product_id} with initial interest score {initial_interest:.1f}")
        except Exception as e:
            logger.error(f"Error handling product launch: {e}")
    
    async def _handle_customer_query(self, message: Message) -> None:
        pass  # Handled in _handle_message
    
    # Message processors
    async def _process_customer_query(self, message: Message) -> Message:
        """Process customer information query"""
        try:
            query_params = message.payload
            segment_id = query_params.get('segment_id')
            
            if segment_id and segment_id in self.customer_segments:
                segment = self.customer_segments[segment_id]
                response_data = {
                    "segment_id": segment_id,
                    "segment_info": segment.__dict__,
                    "purchase_patterns": self.purchase_patterns.get(segment_id, {}),
                    "preferences": self.product_preferences.get(segment_id, [])
                }
            else:
                response_data = {
                    "total_segments": len(self.customer_segments),
                    "total_feedback": len(self.customer_feedback),
                    "sentiment_summary": {
                        sentiment: len(items) for sentiment, items in self.sentiment_trends.items()
                    }
                }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="customer_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_satisfaction_query(self, message: Message) -> Message:
        """Process customer satisfaction query"""
        try:
            query_params = message.payload
            product_id = query_params.get('product_id')
            
            if product_id:
                satisfaction = self.satisfaction_scores.get(product_id, 3.0)
                response_data = {
                    "product_id": product_id,
                    "satisfaction_score": satisfaction,
                    "demand_signal": self.demand_signals.get(product_id, {}).get('demand_signal', 'neutral')
                }
            else:
                response_data = {
                    "avg_satisfaction": sum(self.satisfaction_scores.values()) / len(self.satisfaction_scores) if self.satisfaction_scores else 3.0,
                    "total_products": len(self.satisfaction_scores)
                }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="satisfaction_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _process_segment_analysis_request(self, message: Message) -> Message:
        """Process customer segment analysis request"""
        try:
            analysis_data = await self._get_segment_insights()
            
            response_data = {
                "timestamp": datetime.now().isoformat(),
                "segment_analysis": analysis_data,
                "recommendations": await self._generate_segment_recommendations()
            }
            
            return Message(
                message_type=MessageType.RESPONSE,
                topic="segment_analysis_response",
                payload=response_data
            )
        except Exception as e:
            return Message(
                message_type=MessageType.RESPONSE,
                topic="error",
                payload={"error": str(e)}
            )
    
    async def _generate_segment_recommendations(self) -> Dict:
        """Generate recommendations for each customer segment"""
        try:
            recommendations = {}
            
            for segment_id, segment in self.customer_segments.items():
                segment_feedback = [f for f in self.customer_feedback[-50:] if f.customer_segment == segment_id]
                
                if segment_feedback:
                    avg_rating = sum(f.rating for f in segment_feedback) / len(segment_feedback)
                    
                    if avg_rating < 3.0:
                        recommendations[segment_id] = "Focus on improving product quality and customer service"
                    elif avg_rating < 4.0:
                        recommendations[segment_id] = "Consider targeted promotions and loyalty programs"
                    else:
                        recommendations[segment_id] = "Maintain current offerings and explore premium options"
                else:
                    recommendations[segment_id] = "Gather more customer feedback for this segment"
            
            return recommendations
        except Exception:
            return {}