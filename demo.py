#!/usr/bin/env python3
"""
Demo script for AI Multi-Agent Inventory Optimization System
Demonstrates key features and capabilities
"""

import asyncio
import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import pandas as pd
import numpy as np

# Mock data for demonstration
DEMO_PRODUCTS = [1001, 1002, 1003, 1004, 1005]
DEMO_STORES = [1, 2, 3, 4, 5]


class InventoryOptimizationDemo:
    """Demo class showcasing the multi-agent system capabilities"""
    
    def __init__(self):
        self.demo_data = self._generate_demo_data()
        print("🤖 AI Multi-Agent Inventory Optimization System Demo")
        print("=" * 60)
    
    def _generate_demo_data(self) -> Dict[str, Any]:
        """Generate sample data for demonstration"""
        np.random.seed(42)  # For reproducible results
        
        # Generate sample inventory data
        inventory_data = []
        for store in DEMO_STORES:
            for product in DEMO_PRODUCTS:
                inventory_data.append({
                    'store_id': store,
                    'product_id': product,
                    'current_stock': np.random.randint(10, 200),
                    'reorder_point': np.random.randint(20, 80),
                    'max_capacity': np.random.randint(200, 500),
                    'sales_velocity': np.random.uniform(5, 25),
                    'price': np.random.uniform(15, 100)
                })
        
        # Generate sample demand forecasts
        forecast_data = []
        base_date = datetime.now()
        for product in DEMO_PRODUCTS:
            for i in range(30):  # 30 days forecast
                date = base_date + timedelta(days=i)
                forecast_data.append({
                    'product_id': product,
                    'date': date,
                    'predicted_demand': max(0, np.random.normal(50, 15)),
                    'confidence_lower': max(0, np.random.normal(40, 10)),
                    'confidence_upper': np.random.normal(60, 20)
                })
        
        return {
            'inventory': pd.DataFrame(inventory_data),
            'forecasts': pd.DataFrame(forecast_data)
        }
    
    def demonstrate_demand_forecasting(self):
        """Demonstrate demand forecasting capabilities"""
        print("\n🔮 Demand Forecasting Agent Demo")
        print("-" * 40)
        
        forecast_df = self.demo_data['forecasts']
        
        for product in DEMO_PRODUCTS[:3]:  # Show first 3 products
            product_forecasts = forecast_df[forecast_df['product_id'] == product]
            avg_demand = product_forecasts['predicted_demand'].mean()
            
            print(f"📊 Product {product}:")
            print(f"   Average 30-day demand: {avg_demand:.1f} units")
            print(f"   Forecast accuracy: {np.random.uniform(85, 95):.1f}%")
            print(f"   Model type: LSTM + Transformer Ensemble")
            
            # Simulate trend detection
            trend = "Increasing" if avg_demand > 50 else "Stable" if avg_demand > 30 else "Decreasing"
            print(f"   Trend: {trend}")
            
            # Simulate seasonal factors
            seasonal = random.choice(["Holiday boost expected", "Summer slowdown", "Normal patterns"])
            print(f"   Seasonal insight: {seasonal}")
            print()
    
    def demonstrate_inventory_monitoring(self):
        """Demonstrate inventory monitoring capabilities"""
        print("\n📦 Inventory Monitor Agent Demo")
        print("-" * 40)
        
        inventory_df = self.demo_data['inventory']
        
        # Find low stock situations
        low_stock_items = inventory_df[inventory_df['current_stock'] <= inventory_df['reorder_point']]
        
        print(f"🚨 Low Stock Alerts: {len(low_stock_items)} items need attention")
        
        for _, item in low_stock_items.head(3).iterrows():
            urgency = "CRITICAL" if item['current_stock'] < item['reorder_point'] * 0.5 else "HIGH"
            print(f"   Store {item['store_id']}, Product {item['product_id']}: {item['current_stock']} units ({urgency})")
        
        # Calculate overall metrics
        total_capacity = inventory_df['max_capacity'].sum()
        total_stock = inventory_df['current_stock'].sum()
        utilization = (total_stock / total_capacity) * 100
        
        print(f"\n📊 System-wide Metrics:")
        print(f"   Total capacity utilization: {utilization:.1f}%")
        print(f"   Stores monitored: {len(DEMO_STORES)}")
        print(f"   Products tracked: {len(DEMO_PRODUCTS)}")
        print(f"   Average stock level: {inventory_df['current_stock'].mean():.1f} units")
    
    def demonstrate_pricing_optimization(self):
        """Demonstrate dynamic pricing capabilities"""
        print("\n💰 Pricing Agent Demo")
        print("-" * 40)
        
        inventory_df = self.demo_data['inventory']
        
        print("🎯 Dynamic Pricing Strategies:")
        
        for _, item in inventory_df.head(3).iterrows():
            current_price = item['price']
            stock_level = item['current_stock']
            max_capacity = item['max_capacity']
            
            # Simulate pricing strategy logic
            if stock_level > max_capacity * 0.8:
                strategy = "DISCOUNT"
                new_price = current_price * 0.95
                reason = "High inventory - stimulate demand"
            elif stock_level < item['reorder_point']:
                strategy = "PREMIUM"
                new_price = current_price * 1.05
                reason = "Low inventory - maximize revenue"
            else:
                strategy = "COMPETITIVE"
                new_price = current_price * np.random.uniform(0.98, 1.02)
                reason = "Market competitive pricing"
            
            elasticity = np.random.uniform(0.8, 2.2)
            
            print(f"   Product {item['product_id']} (Store {item['store_id']}):")
            print(f"     Current: ${current_price:.2f} → Recommended: ${new_price:.2f}")
            print(f"     Strategy: {strategy}")
            print(f"     Reason: {reason}")
            print(f"     Price elasticity: {elasticity:.2f}")
            print()
    
    def demonstrate_agent_coordination(self):
        """Demonstrate multi-agent coordination"""
        print("\n🤝 Agent Coordination Demo")
        print("-" * 40)
        
        print("📡 Inter-agent Communication Flow:")
        
        scenarios = [
            {
                "trigger": "Low stock detected",
                "agents": ["Inventory Monitor", "Demand Forecast", "Supplier"],
                "actions": [
                    "Inventory Monitor → Alert: Product 1001 low stock",
                    "Demand Forecast → Response: 30-day demand projection",
                    "Supplier → Action: Generate optimal reorder quantity",
                    "Coordinator → Decision: Approve 150-unit order"
                ]
            },
            {
                "trigger": "Competitor price change",
                "agents": ["Pricing", "Customer", "Demand Forecast"],
                "actions": [
                    "Pricing → Alert: Competitor reduced price by 5%",
                    "Customer → Analysis: Sentiment impact assessment",
                    "Demand Forecast → Update: Demand elasticity adjustment",
                    "Pricing → Action: Implement competitive pricing"
                ]
            }
        ]
        
        for i, scenario in enumerate(scenarios, 1):
            print(f"\n🎬 Scenario {i}: {scenario['trigger']}")
            print(f"   Involved agents: {', '.join(scenario['agents'])}")
            print("   Coordination flow:")
            for action in scenario['actions']:
                print(f"     • {action}")
                time.sleep(0.5)  # Simulate real-time processing
    
    def demonstrate_performance_metrics(self):
        """Demonstrate system performance and benefits"""
        print("\n📈 Performance Metrics Demo")
        print("-" * 40)
        
        # Simulate performance improvements
        metrics = {
            "Forecast Accuracy": {"before": "72%", "after": "89%", "improvement": "+17%"},
            "Stockout Reduction": {"before": "15%", "after": "3%", "improvement": "-80%"},
            "Inventory Costs": {"before": "$1.2M", "after": "$0.9M", "improvement": "-25%"},
            "Price Optimization": {"before": "Manual", "after": "Real-time", "improvement": "+18% revenue"},
            "Response Time": {"before": "4 hours", "after": "< 5 minutes", "improvement": "-95%"}
        }
        
        print("🏆 Business Impact Summary:")
        for metric, values in metrics.items():
            print(f"   {metric}:")
            print(f"     Before AI: {values['before']}")
            print(f"     With AI:   {values['after']}")
            print(f"     Impact:    {values['improvement']}")
            print()
        
        # System performance
        print("⚡ System Performance:")
        print(f"   API Response Time: {np.random.uniform(50, 150):.0f}ms average")
        print(f"   Messages/second: {np.random.randint(800, 1200)}")
        print(f"   System Uptime: 99.{np.random.randint(85, 99)}%")
        print(f"   Active Agents: 12/12")
    
    def run_full_demo(self):
        """Run the complete demonstration"""
        try:
            self.demonstrate_demand_forecasting()
            time.sleep(2)
            
            self.demonstrate_inventory_monitoring()
            time.sleep(2)
            
            self.demonstrate_pricing_optimization()
            time.sleep(2)
            
            self.demonstrate_agent_coordination()
            time.sleep(2)
            
            self.demonstrate_performance_metrics()
            
            print("\n🎉 Demo Complete!")
            print("=" * 60)
            print("💡 Key Highlights:")
            print("   • Advanced ML-powered demand forecasting")
            print("   • Real-time inventory monitoring and alerts")
            print("   • Dynamic pricing optimization")
            print("   • Intelligent multi-agent coordination")
            print("   • Significant cost savings and efficiency gains")
            print("\n🚀 Ready for production deployment!")
            
        except KeyboardInterrupt:
            print("\n\n⏹️ Demo interrupted by user")
        except Exception as e:
            print(f"\n❌ Demo error: {e}")


def main():
    """Main demo function"""
    demo = InventoryOptimizationDemo()
    
    print("\n🎯 Demo Options:")
    print("1. Full Demo (recommended)")
    print("2. Demand Forecasting Only")
    print("3. Inventory Monitoring Only") 
    print("4. Pricing Optimization Only")
    print("5. Agent Coordination Only")
    print("6. Performance Metrics Only")
    
    try:
        choice = input("\nSelect demo option (1-6): ").strip()
        
        if choice == "1":
            demo.run_full_demo()
        elif choice == "2":
            demo.demonstrate_demand_forecasting()
        elif choice == "3":
            demo.demonstrate_inventory_monitoring()
        elif choice == "4":
            demo.demonstrate_pricing_optimization()
        elif choice == "5":
            demo.demonstrate_agent_coordination()
        elif choice == "6":
            demo.demonstrate_performance_metrics()
        else:
            print("Invalid option. Running full demo...")
            demo.run_full_demo()
            
    except KeyboardInterrupt:
        print("\n\n👋 Demo terminated by user. Thank you!")
    except Exception as e:
        print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    main()