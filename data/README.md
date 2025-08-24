# Data Directory

This directory contains data files for the AI Multi-Agent Inventory Optimization System.

## File Structure

- `sample_demand_forecasting.csv` - Sample demand forecasting data for testing
- `sample_inventory_monitoring.csv` - Sample inventory monitoring data for testing  
- `sample_pricing_optimization.csv` - Sample pricing optimization data for testing

## Data Format

### Demand Forecasting Data
- **Product ID**: Unique identifier for each product
- **Date**: Date of the record (YYYY-MM-DD format)
- **Store ID**: Unique identifier for each store
- **Sales Quantity**: Number of units sold
- **Price**: Product price
- **Promotions**: Yes/No for promotional activities
- **Seasonality Factors**: Holiday, Festival, or None
- **External Factors**: Weather, Economic Indicator, Competitor Pricing, or None
- **Demand Trend**: Increasing, Decreasing, or Stable
- **Customer Segments**: Budget, Regular, or Premium

## Data Sources

For the full dataset, please ensure you have the complete CSV files:
- `demand_forecasting.csv`
- `inventory_monitoring.csv`
- `pricing_optimization.csv`

## Privacy and Security

- All data should be anonymized before use
- Sensitive business information should not be committed to version control
- Use environment variables for database connections and API keys