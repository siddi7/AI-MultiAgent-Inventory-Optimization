"""
Streamlit Dashboard for AI Multi-Agent Inventory Optimization
Real-time visualization and monitoring
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import numpy as np
import requests
import time
from datetime import datetime, timedelta
import json

# Configure Streamlit page
st.set_page_config(
    page_title="AI Multi-Agent Inventory Optimization",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .status-good { color: #28a745; }
    .status-warning { color: #ffc107; }
    .status-critical { color: #dc3545; }
    </style>
""", unsafe_allow_html=True)

# API Configuration
API_BASE_URL = "http://localhost:8000/api/v1"

def get_api_data(endpoint):
    """Get data from API with error handling"""
    try:
        response = requests.get(f"{API_BASE_URL}{endpoint}", timeout=5)
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except:
        return None

def create_sample_data():
    """Create sample data for demo when API is not available"""
    return {
        "inventory_status": {
            "total_stores": 5,
            "inventory_status": [
                {"store_id": i, "total_items": np.random.randint(100, 500), 
                 "low_stock_items": np.random.randint(5, 25),
                 "capacity_utilization": np.random.uniform(0.4, 0.9)}
                for i in range(1, 6)
            ]
        },
        "system_health": {
            "health_score": np.random.uniform(85, 98),
            "total_agents": 12,
            "healthy_agents": np.random.randint(10, 12),
            "status": "HEALTHY"
        },
        "forecasts": {
            "total_products_with_forecasts": np.random.randint(45, 50),
            "model_performance": {
                "accuracy_metrics": {
                    "ensemble_r2": np.random.uniform(0.8, 0.9),
                    "lstm_mae": np.random.uniform(10, 20),
                    "transformer_mape": np.random.uniform(8, 15)
                }
            }
        },
        "pricing": {
            "total_products": 50,
            "active_strategies": np.random.randint(35, 45),
            "avg_price": np.random.uniform(45, 75)
        }
    }

# Main Dashboard
def main():
    # Header
    st.markdown('<h1 class="main-header">🤖 AI Multi-Agent Inventory Optimization System</h1>', 
                unsafe_allow_html=True)
    
    # Sidebar for controls
    st.sidebar.title("📊 Dashboard Controls")
    
    # Auto-refresh toggle
    auto_refresh = st.sidebar.checkbox("Auto Refresh (30s)", value=True)
    
    # Manual refresh button
    if st.sidebar.button("🔄 Refresh Now"):
        st.experimental_rerun()
    
    # Store filter
    selected_stores = st.sidebar.multiselect(
        "Select Stores",
        options=list(range(1, 6)),
        default=list(range(1, 6))
    )
    
    # Get data from API or use sample data
    data = {}
    data["inventory"] = get_api_data("/inventory/status") or create_sample_data()["inventory_status"]
    data["health"] = get_api_data("/analytics/system/health") or create_sample_data()["system_health"]
    data["forecasts"] = get_api_data("/forecasting/summary") or create_sample_data()["forecasts"]
    data["pricing"] = get_api_data("/pricing/summary") or create_sample_data()["pricing"]
    
    # System Status Overview
    st.header("🎯 System Status Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        health_score = data["health"].get("health_score", 0)
        status_color = "status-good" if health_score >= 90 else "status-warning" if health_score >= 70 else "status-critical"
        st.markdown(f'<div class="metric-card"><h3 class="{status_color}">System Health</h3><h2>{health_score:.1f}%</h2></div>', 
                   unsafe_allow_html=True)
    
    with col2:
        total_agents = data["health"].get("total_agents", 0)
        healthy_agents = data["health"].get("healthy_agents", 0)
        st.markdown(f'<div class="metric-card"><h3>Active Agents</h3><h2>{healthy_agents}/{total_agents}</h2></div>', 
                   unsafe_allow_html=True)
    
    with col3:
        total_stores = data["inventory"].get("total_stores", 0)
        st.markdown(f'<div class="metric-card"><h3>Monitored Stores</h3><h2>{total_stores}</h2></div>', 
                   unsafe_allow_html=True)
    
    with col4:
        total_products = data["forecasts"].get("total_products_with_forecasts", 0)
        st.markdown(f'<div class="metric-card"><h3>Forecasted Products</h3><h2>{total_products}</h2></div>', 
                   unsafe_allow_html=True)
    
    # Real-time Metrics
    st.header("📈 Real-time Metrics")
    
    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["📦 Inventory", "🔮 Forecasting", "💰 Pricing", "🏪 Store Performance"])
    
    with tab1:
        inventory_dashboard(data["inventory"], selected_stores)
    
    with tab2:
        forecasting_dashboard(data["forecasts"])
    
    with tab3:
        pricing_dashboard(data["pricing"])
    
    with tab4:
        store_performance_dashboard(data["inventory"], selected_stores)
    
    # Agent Activity Timeline
    st.header("🤖 Agent Activity")
    agent_activity_timeline()
    
    # Auto-refresh mechanism
    if auto_refresh:
        time.sleep(30)
        st.experimental_rerun()

def inventory_dashboard(inventory_data, selected_stores):
    """Inventory monitoring dashboard"""
    st.subheader("📦 Inventory Status")
    
    # Filter data by selected stores
    inventory_items = inventory_data.get("inventory_status", [])
    filtered_items = [item for item in inventory_items if item.get("store_id") in selected_stores]
    
    if not filtered_items:
        st.warning("No data available for selected stores")
        return
    
    # Inventory metrics
    col1, col2 = st.columns(2)
    
    with col1:
        # Stock levels by store
        df_stock = pd.DataFrame(filtered_items)
        
        fig_stock = px.bar(
            df_stock,
            x="store_id",
            y=["total_items", "low_stock_items"],
            title="Stock Levels by Store",
            labels={"value": "Number of Items", "store_id": "Store ID"},
            color_discrete_map={"total_items": "#1f77b4", "low_stock_items": "#ff7f0e"}
        )
        fig_stock.update_layout(height=400)
        st.plotly_chart(fig_stock, use_container_width=True)
    
    with col2:
        # Capacity utilization
        fig_capacity = go.Figure()
        
        for item in filtered_items:
            store_id = item.get("store_id")
            utilization = item.get("capacity_utilization", 0) * 100
            
            color = "#28a745" if utilization < 70 else "#ffc107" if utilization < 85 else "#dc3545"
            
            fig_capacity.add_trace(go.Bar(
                x=[f"Store {store_id}"],
                y=[utilization],
                name=f"Store {store_id}",
                marker_color=color,
                showlegend=False
            ))
        
        fig_capacity.update_layout(
            title="Warehouse Capacity Utilization (%)",
            yaxis_title="Utilization %",
            height=400,
            yaxis=dict(range=[0, 100])
        )
        st.plotly_chart(fig_capacity, use_container_width=True)
    
    # Low stock alerts
    st.subheader("⚠️ Low Stock Alerts")
    
    alerts_data = []
    for item in filtered_items:
        if item.get("low_stock_items", 0) > 0:
            alerts_data.append({
                "Store ID": item.get("store_id"),
                "Low Stock Items": item.get("low_stock_items"),
                "Total Items": item.get("total_items"),
                "Percentage": f"{(item.get('low_stock_items', 0) / max(item.get('total_items', 1), 1)) * 100:.1f}%"
            })
    
    if alerts_data:
        df_alerts = pd.DataFrame(alerts_data)
        st.dataframe(df_alerts, use_container_width=True)
    else:
        st.success("✅ No low stock alerts at this time")

def forecasting_dashboard(forecast_data):
    """Demand forecasting dashboard"""
    st.subheader("🔮 Demand Forecasting")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Model performance metrics
        performance = forecast_data.get("model_performance", {}).get("accuracy_metrics", {})
        
        metrics_df = pd.DataFrame({
            "Metric": ["R² Score", "MAE", "MAPE"],
            "Value": [
                performance.get("ensemble_r2", 0.85),
                performance.get("lstm_mae", 15.2),
                performance.get("transformer_mape", 12.5)
            ],
            "Target": [0.9, 10.0, 10.0]
        })
        
        fig_performance = go.Figure()
        
        fig_performance.add_trace(go.Bar(
            x=metrics_df["Metric"],
            y=metrics_df["Value"],
            name="Current",
            marker_color="#1f77b4"
        ))
        
        fig_performance.add_trace(go.Scatter(
            x=metrics_df["Metric"],
            y=metrics_df["Target"],
            mode="markers",
            name="Target",
            marker=dict(color="#ff7f0e", size=10, symbol="diamond")
        ))
        
        fig_performance.update_layout(
            title="Model Performance Metrics",
            yaxis_title="Value",
            height=400
        )
        st.plotly_chart(fig_performance, use_container_width=True)
    
    with col2:
        # Sample forecast visualization
        dates = pd.date_range(start=datetime.now(), periods=30, freq='D')
        forecast_values = np.random.normal(100, 15, 30).cumsum()
        confidence_upper = forecast_values * 1.1
        confidence_lower = forecast_values * 0.9
        
        fig_forecast = go.Figure()
        
        fig_forecast.add_trace(go.Scatter(
            x=dates,
            y=forecast_values,
            mode='lines',
            name='Forecast',
            line=dict(color='#1f77b4')
        ))
        
        fig_forecast.add_trace(go.Scatter(
            x=dates.tolist() + dates[::-1].tolist(),
            y=confidence_upper.tolist() + confidence_lower[::-1].tolist(),
            fill='toself',
            fillcolor='rgba(31, 119, 180, 0.2)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Confidence Interval'
        ))
        
        fig_forecast.update_layout(
            title="30-Day Demand Forecast (Sample Product)",
            xaxis_title="Date",
            yaxis_title="Predicted Demand",
            height=400
        )
        st.plotly_chart(fig_forecast, use_container_width=True)
    
    # Forecast summary
    total_forecasts = forecast_data.get("total_products_with_forecasts", 0)
    st.metric("Total Products with Active Forecasts", total_forecasts)

def pricing_dashboard(pricing_data):
    """Dynamic pricing dashboard"""
    st.subheader("💰 Dynamic Pricing")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Pricing strategy distribution
        strategies = ["COMPETITIVE", "PREMIUM", "DISCOUNT", "DYNAMIC"]
        strategy_counts = [np.random.randint(5, 15) for _ in strategies]
        
        fig_strategies = px.pie(
            values=strategy_counts,
            names=strategies,
            title="Pricing Strategy Distribution"
        )
        fig_strategies.update_layout(height=400)
        st.plotly_chart(fig_strategies, use_container_width=True)
    
    with col2:
        # Price elasticity distribution
        elasticity_ranges = ["Low (< 1.0)", "Medium (1.0-2.0)", "High (> 2.0)"]
        elasticity_counts = [20, 25, 5]
        
        fig_elasticity = px.bar(
            x=elasticity_ranges,
            y=elasticity_counts,
            title="Price Elasticity Distribution",
            labels={"x": "Elasticity Range", "y": "Number of Products"}
        )
        fig_elasticity.update_layout(height=400)
        st.plotly_chart(fig_elasticity, use_container_width=True)
    
    # Pricing metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Products", pricing_data.get("total_products", 0))
    
    with col2:
        st.metric("Active Strategies", pricing_data.get("active_strategies", 0))
    
    with col3:
        avg_price = pricing_data.get("avg_price", 0)
        st.metric("Average Price", f"${avg_price:.2f}")

def store_performance_dashboard(inventory_data, selected_stores):
    """Store performance comparison"""
    st.subheader("🏪 Store Performance Comparison")
    
    inventory_items = inventory_data.get("inventory_status", [])
    filtered_items = [item for item in inventory_items if item.get("store_id") in selected_stores]
    
    if not filtered_items:
        st.warning("No data available for selected stores")
        return
    
    # Performance metrics comparison
    df_performance = pd.DataFrame(filtered_items)
    
    # Normalize metrics for comparison
    df_performance["efficiency_score"] = (
        (1 - df_performance["capacity_utilization"]) * 0.3 +  # Lower utilization is better
        (1 - df_performance["low_stock_items"] / df_performance["total_items"]) * 0.7  # Fewer low stock items is better
    ) * 100
    
    # Create performance chart
    fig_performance = go.Figure()
    
    fig_performance.add_trace(go.Scatter(
        x=df_performance["store_id"],
        y=df_performance["efficiency_score"],
        mode='markers+lines',
        name='Efficiency Score',
        marker=dict(size=12, color=df_performance["efficiency_score"], colorscale="Viridis"),
        line=dict(width=2)
    ))
    
    fig_performance.update_layout(
        title="Store Efficiency Score",
        xaxis_title="Store ID",
        yaxis_title="Efficiency Score (%)",
        height=400,
        yaxis=dict(range=[0, 100])
    )
    st.plotly_chart(fig_performance, use_container_width=True)
    
    # Performance table
    st.subheader("📊 Detailed Performance Metrics")
    
    performance_table = df_performance[["store_id", "total_items", "low_stock_items", "capacity_utilization", "efficiency_score"]].copy()
    performance_table["capacity_utilization"] = (performance_table["capacity_utilization"] * 100).round(1)
    performance_table["efficiency_score"] = performance_table["efficiency_score"].round(1)
    
    performance_table.columns = ["Store ID", "Total Items", "Low Stock Items", "Capacity Util. (%)", "Efficiency Score (%)"]
    
    st.dataframe(performance_table, use_container_width=True)

def agent_activity_timeline():
    """Agent activity timeline"""
    st.subheader("🤖 Recent Agent Activity")
    
    # Generate sample activity data
    activities = [
        {"time": datetime.now() - timedelta(minutes=5), "agent": "Inventory Monitor", "action": "Low stock alert generated", "status": "completed"},
        {"time": datetime.now() - timedelta(minutes=12), "agent": "Pricing Agent", "action": "Price optimization completed", "status": "completed"},
        {"time": datetime.now() - timedelta(minutes=18), "agent": "Demand Forecast", "action": "Forecast model updated", "status": "completed"},
        {"time": datetime.now() - timedelta(minutes=25), "agent": "Supplier Agent", "action": "Purchase order created", "status": "in_progress"},
        {"time": datetime.now() - timedelta(minutes=32), "agent": "Customer Agent", "action": "Sentiment analysis completed", "status": "completed"}
    ]
    
    for activity in activities:
        time_str = activity["time"].strftime("%H:%M:%S")
        status_icon = "✅" if activity["status"] == "completed" else "🔄"
        
        st.write(f"{status_icon} **{time_str}** - {activity['agent']}: {activity['action']}")

# Add status indicator in sidebar
def show_connection_status():
    """Show API connection status in sidebar"""
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔗 Connection Status")
    
    # Test API connection
    health_data = get_api_data("/analytics/system/health")
    
    if health_data:
        st.sidebar.success("✅ API Connected")
        st.sidebar.write(f"Last updated: {datetime.now().strftime('%H:%M:%S')}")
    else:
        st.sidebar.error("❌ API Disconnected")
        st.sidebar.write("Using sample data")

if __name__ == "__main__":
    show_connection_status()
    main()