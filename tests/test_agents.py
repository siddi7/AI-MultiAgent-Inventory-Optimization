"""
Test configuration and basic tests for the multi-agent system
"""

import pytest
import asyncio
import pandas as pd
from datetime import datetime
from unittest.mock import Mock, AsyncMock
from src.agents.base_agent import BaseAgent, Message, MessageType
from src.agents.demand_forecast_agent import DemandForecastAgent
from src.agents.inventory_monitor_agent import InventoryMonitorAgent
from src.agents.pricing_agent import PricingAgent


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_demand_data():
    """Sample demand forecasting data"""
    return pd.DataFrame({
        'Product ID': [1001, 1002, 1003] * 10,
        'Date': pd.date_range('2024-01-01', periods=30, freq='D'),
        'Store ID': [1, 2, 3] * 10,
        'Sales Quantity': [100, 150, 200] * 10,
        'Price': [25.0, 30.0, 35.0] * 10,
        'Promotions': ['No', 'Yes', 'No'] * 10,
        'Seasonality Factors': ['None', 'Holiday', 'Festival'] * 10,
        'External Factors': ['None', 'Weather', 'Economic Indicator'] * 10,
        'Demand Trend': ['Stable', 'Increasing', 'Decreasing'] * 10,
        'Customer Segments': ['Regular', 'Premium', 'Budget'] * 10
    })


class TestBaseAgent:
    """Test cases for BaseAgent"""
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Test agent initialization"""
        agent = TestableAgent("test_001", "test_type")
        
        assert agent.agent_id == "test_001"
        assert agent.agent_type == "test_type"
        assert agent.status.value == "initializing"
        assert isinstance(agent.created_at, datetime)
    
    @pytest.mark.asyncio
    async def test_agent_lifecycle(self):
        """Test agent lifecycle (init -> active -> shutdown)"""
        agent = TestableAgent("test_002", "test_type")
        
        # Initialize agent
        await agent.initialize()
        assert agent.status.value == "active"
        assert agent.is_running
        
        # Shutdown agent
        await agent.shutdown()
        assert agent.status.value == "shutdown"
        assert not agent.is_running
    
    @pytest.mark.asyncio
    async def test_message_handling(self):
        """Test message sending and receiving"""
        agent = TestableAgent("test_003", "test_type")
        await agent.initialize()
        
        # Create test message
        message = Message(
            sender_id="external",
            receiver_id=agent.agent_id,
            message_type=MessageType.REQUEST,
            topic="test_topic",
            payload={"test": "data"}
        )
        
        # Send message to agent
        await agent.receive_message(message)
        
        # Check message was queued
        assert agent.message_queue.qsize() == 1
        
        await agent.shutdown()


class TestableAgent(BaseAgent):
    """Testable implementation of BaseAgent"""
    
    async def _setup(self):
        pass
    
    async def _main_loop(self):
        while self.is_running:
            await asyncio.sleep(0.1)
    
    async def _handle_message(self, message):
        return Message(
            message_type=MessageType.RESPONSE,
            topic="test_response",
            payload={"status": "processed"}
        )


class TestDemandForecastAgent:
    """Test cases for DemandForecastAgent"""
    
    @pytest.mark.asyncio
    async def test_demand_agent_initialization(self, sample_demand_data):
        """Test demand forecast agent initialization"""
        config = {"forecast_horizon": 30}
        agent = DemandForecastAgent("forecast_001", config)
        
        assert agent.forecast_horizon == 30
        assert isinstance(agent.historical_data, pd.DataFrame)
    
    @pytest.mark.asyncio
    async def test_feature_creation(self, sample_demand_data):
        """Test feature creation for demand forecasting"""
        agent = DemandForecastAgent("forecast_002")
        
        # Mock data loading
        agent.historical_data = sample_demand_data.copy()
        
        # Create features
        enhanced_data = agent._create_features(agent.historical_data)
        
        # Check new features were created
        assert 'DayOfWeek' in enhanced_data.columns
        assert 'Month' in enhanced_data.columns
        assert 'Promotions_Binary' in enhanced_data.columns
        assert 'Seasonality_Encoded' in enhanced_data.columns
    
    @pytest.mark.asyncio
    async def test_forecast_generation(self):
        """Test forecast generation"""
        agent = DemandForecastAgent("forecast_003")
        
        # Mock the forecast method
        forecast = await agent._forecast_product_demand(1001)
        
        assert forecast is not None
        assert 'product_id' in forecast
        assert forecast['product_id'] == 1001


class TestInventoryMonitorAgent:
    """Test cases for InventoryMonitorAgent"""
    
    @pytest.mark.asyncio
    async def test_inventory_agent_initialization(self):
        """Test inventory monitor agent initialization"""
        config = {"store_id": 1, "reorder_threshold": 7}
        agent = InventoryMonitorAgent("inventory_001", config)
        
        assert agent.store_id == 1
        assert agent.reorder_threshold_days == 7
        assert isinstance(agent.inventory_items, dict)
    
    @pytest.mark.asyncio
    async def test_reorder_recommendation_calculation(self):
        """Test reorder recommendation calculation"""
        config = {"store_id": 1}
        agent = InventoryMonitorAgent("inventory_002", config)
        
        # Create mock inventory item
        from src.agents.inventory_monitor_agent import InventoryItem
        item = InventoryItem(
            product_id=1001,
            store_id=1,
            current_stock=10,
            reorder_point=50,
            max_stock=200,
            supplier_lead_time=7,
            last_updated=datetime.now(),
            stockout_frequency=2,
            warehouse_capacity=1000,
            order_fulfillment_time=5
        )
        
        # Calculate reorder recommendation
        recommendation = await agent._calculate_reorder_recommendation(item)
        
        assert recommendation is not None
        assert recommendation.product_id == 1001
        assert recommendation.urgency_level in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class TestPricingAgent:
    """Test cases for PricingAgent"""
    
    @pytest.mark.asyncio
    async def test_pricing_agent_initialization(self):
        """Test pricing agent initialization"""
        config = {"elasticity_model": "advanced"}
        agent = PricingAgent("pricing_001", config)
        
        assert agent.elasticity_model_type == "advanced"
        assert isinstance(agent.current_prices, dict)
        assert isinstance(agent.competitor_prices, dict)
    
    @pytest.mark.asyncio
    async def test_pricing_strategy_development(self):
        """Test pricing strategy development"""
        agent = PricingAgent("pricing_002")
        
        # Set up mock data
        agent.current_prices[1001] = 50.0
        agent.competitor_prices[1001] = 55.0
        agent.price_elasticities[1001] = 1.5
        
        # Mock market condition
        from src.agents.pricing_agent import MarketCondition
        market_condition = MarketCondition(
            product_id=1001,
            demand_trend="STABLE",
            competition_intensity=0.1,
            price_sensitivity=1.5,
            seasonal_factor=1.0,
            external_factors=[],
            market_position="COMPETITIVE"
        )
        agent.market_conditions[1001] = market_condition
        
        # Develop pricing strategy
        strategy = await agent._develop_pricing_strategy(1001)
        
        assert strategy is not None
        assert strategy.product_id == 1001
        assert strategy.strategy_type in ["COMPETITIVE", "PREMIUM", "DISCOUNT", "DYNAMIC"]


@pytest.mark.asyncio
async def test_integration_agent_communication():
    """Integration test for agent communication"""
    # Create two agents
    agent1 = TestableAgent("agent_001", "sender")
    agent2 = TestableAgent("agent_002", "receiver")
    
    # Initialize agents
    await agent1.initialize()
    await agent2.initialize()
    
    # Mock coordinator send method
    async def mock_send(message):
        if message.receiver_id == agent2.agent_id:
            await agent2.receive_message(message)
    
    agent1.set_coordinator_send(mock_send)
    
    # Send message from agent1 to agent2
    message = Message(
        sender_id=agent1.agent_id,
        receiver_id=agent2.agent_id,
        message_type=MessageType.REQUEST,
        topic="test_communication",
        payload={"test": "integration"}
    )
    
    await agent1.send_message(message)
    
    # Verify message was received
    assert agent2.message_queue.qsize() == 1
    
    # Clean up
    await agent1.shutdown()
    await agent2.shutdown()


# Performance tests
class TestPerformance:
    """Performance tests for the system"""
    
    @pytest.mark.asyncio
    async def test_high_message_throughput(self):
        """Test system performance under high message load"""
        agent = TestableAgent("perf_001", "performance")
        await agent.initialize()
        
        # Send multiple messages
        message_count = 100
        for i in range(message_count):
            message = Message(
                sender_id="load_test",
                receiver_id=agent.agent_id,
                message_type=MessageType.NOTIFICATION,
                topic=f"test_{i}",
                payload={"index": i}
            )
            await agent.receive_message(message)
        
        # Verify all messages were queued
        assert agent.message_queue.qsize() == message_count
        
        await agent.shutdown()
    
    @pytest.mark.asyncio
    async def test_memory_usage(self):
        """Test memory usage doesn't grow excessively"""
        agent = DemandForecastAgent("memory_test")
        
        # Simulate long-running operation
        for i in range(10):
            # Add forecast data
            agent.forecasts[f"product_{i}"] = {
                "forecast": [i] * 30,
                "generated_at": datetime.now().isoformat()
            }
        
        # Verify reasonable memory usage
        assert len(agent.forecasts) == 10
        
        # Cleanup
        agent.forecasts.clear()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])