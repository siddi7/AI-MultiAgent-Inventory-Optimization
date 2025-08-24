"""
Multi-Objective Optimization Module
Advanced Pareto optimization for inventory management balancing costs, service levels, and satisfaction
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
from scipy.optimize import differential_evolution
from sklearn.preprocessing import MinMaxScaler
import matplotlib.pyplot as plt
from loguru import logger
import asyncio
from datetime import datetime


@dataclass
class OptimizationObjective:
    """Individual optimization objective"""
    name: str
    weight: float
    minimize: bool = True
    current_value: float = 0.0
    target_value: Optional[float] = None


@dataclass
class InventoryDecision:
    """Inventory decision variables"""
    product_id: int
    reorder_point: float
    reorder_quantity: float
    safety_stock: float
    service_level: float


@dataclass
class ParetoSolution:
    """Pareto optimal solution"""
    decisions: List[InventoryDecision]
    objectives: Dict[str, float]
    dominance_rank: int
    crowding_distance: float


class MultiObjectiveOptimizer:
    """
    Advanced multi-objective optimization for inventory management
    Uses NSGA-II algorithm for Pareto optimization
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # Optimization objectives
        self.objectives = [
            OptimizationObjective("inventory_cost", 0.4, minimize=True),
            OptimizationObjective("stockout_probability", 0.3, minimize=True),
            OptimizationObjective("customer_satisfaction", 0.3, minimize=False)
        ]
        
        # Optimization parameters
        self.population_size = self.config.get('population_size', 100)
        self.generations = self.config.get('generations', 50)
        self.crossover_prob = self.config.get('crossover_prob', 0.9)
        self.mutation_prob = self.config.get('mutation_prob', 0.1)
        
        # Data storage
        self.pareto_solutions: List[ParetoSolution] = []
        self.optimization_history = []
        self.scaler = MinMaxScaler()
        
        logger.info("🎯 Multi-Objective Optimizer initialized")
    
    async def optimize_inventory_policies(
        self, 
        products_data: pd.DataFrame,
        constraints: Dict[str, Any] = None
    ) -> List[ParetoSolution]:
        """
        Optimize inventory policies using multi-objective approach
        """
        try:
            logger.info("🚀 Starting multi-objective optimization...")
            
            # Prepare data
            products = self._prepare_optimization_data(products_data)
            
            # Define constraints
            constraints = constraints or self._get_default_constraints()
            
            # Run NSGA-II optimization
            pareto_front = await self._nsga_ii_optimization(products, constraints)
            
            # Evaluate solutions
            evaluated_solutions = self._evaluate_pareto_solutions(pareto_front)
            
            # Store results
            self.pareto_solutions = evaluated_solutions
            
            logger.info(f"✅ Optimization complete. Found {len(evaluated_solutions)} Pareto optimal solutions")
            
            return evaluated_solutions
            
        except Exception as e:
            logger.error(f"Error in multi-objective optimization: {e}")
            return []
    
    def _prepare_optimization_data(self, data: pd.DataFrame) -> List[Dict]:
        """Prepare data for optimization"""
        products = []
        
        for _, row in data.iterrows():
            product = {
                'id': row.get('Product ID', 0),
                'demand_mean': row.get('Sales Quantity', 50),
                'demand_std': row.get('Sales Quantity', 50) * 0.2,  # Assume 20% CV
                'unit_cost': row.get('Price', 50) * 0.6,  # Assume 60% cost ratio
                'holding_cost_rate': 0.25,  # 25% annual holding cost
                'stockout_cost': row.get('Price', 50) * 2,  # Lost sales cost
                'lead_time': 7,  # 7 days lead time
                'service_level_target': 0.95
            }
            products.append(product)
        
        return products
    
    def _get_default_constraints(self) -> Dict[str, Any]:
        """Get default optimization constraints"""
        return {
            'min_service_level': 0.85,
            'max_service_level': 0.99,
            'min_reorder_point': 1,
            'max_reorder_point': 1000,
            'min_reorder_quantity': 1,
            'max_reorder_quantity': 1000,
            'min_safety_stock': 0,
            'max_safety_stock': 500,
            'budget_constraint': 1000000  # Total inventory budget
        }
    
    async def _nsga_ii_optimization(
        self, 
        products: List[Dict], 
        constraints: Dict
    ) -> List[ParetoSolution]:
        """
        NSGA-II multi-objective optimization algorithm
        """
        try:
            # Initialize population
            population = self._initialize_population(products, constraints)
            
            # Evolution loop
            for generation in range(self.generations):
                # Evaluate objectives
                for individual in population:
                    individual.objectives = self._evaluate_objectives(individual, products)
                
                # Non-dominated sorting
                fronts = self._non_dominated_sort(population)
                
                # Crowding distance assignment
                for front in fronts:
                    self._assign_crowding_distance(front)
                
                # Selection and reproduction
                if generation < self.generations - 1:
                    population = self._create_next_generation(population, fronts)
                
                # Log progress
                if generation % 10 == 0:
                    logger.info(f"Generation {generation}: {len(fronts[0])} Pareto solutions")
            
            # Return Pareto front (first front)
            return fronts[0] if fronts else []
            
        except Exception as e:
            logger.error(f"Error in NSGA-II optimization: {e}")
            return []
    
    def _initialize_population(
        self, 
        products: List[Dict], 
        constraints: Dict
    ) -> List[ParetoSolution]:
        """Initialize random population"""
        population = []
        
        for _ in range(self.population_size):
            decisions = []
            
            for product in products:
                # Random decision variables within constraints
                reorder_point = np.random.uniform(
                    constraints['min_reorder_point'],
                    min(constraints['max_reorder_point'], product['demand_mean'] * 2)
                )
                
                reorder_quantity = np.random.uniform(
                    constraints['min_reorder_quantity'],
                    min(constraints['max_reorder_quantity'], product['demand_mean'] * 4)
                )
                
                safety_stock = np.random.uniform(
                    constraints['min_safety_stock'],
                    min(constraints['max_safety_stock'], product['demand_mean'])
                )
                
                service_level = np.random.uniform(
                    constraints['min_service_level'],
                    constraints['max_service_level']
                )
                
                decision = InventoryDecision(
                    product_id=product['id'],
                    reorder_point=reorder_point,
                    reorder_quantity=reorder_quantity,
                    safety_stock=safety_stock,
                    service_level=service_level
                )
                decisions.append(decision)
            
            solution = ParetoSolution(
                decisions=decisions,
                objectives={},
                dominance_rank=0,
                crowding_distance=0.0
            )
            population.append(solution)
        
        return population
    
    def _evaluate_objectives(
        self, 
        solution: ParetoSolution, 
        products: List[Dict]
    ) -> Dict[str, float]:
        """Evaluate all objectives for a solution"""
        total_inventory_cost = 0
        total_stockout_prob = 0
        total_satisfaction = 0
        
        for i, decision in enumerate(solution.decisions):
            product = products[i]
            
            # Calculate inventory cost
            avg_inventory = decision.safety_stock + (decision.reorder_quantity / 2)
            annual_holding_cost = avg_inventory * product['unit_cost'] * product['holding_cost_rate']
            
            # Calculate ordering cost (assumed fixed cost per order)
            annual_demand = product['demand_mean'] * 365
            orders_per_year = annual_demand / decision.reorder_quantity
            annual_ordering_cost = orders_per_year * 50  # $50 per order
            
            total_inventory_cost += annual_holding_cost + annual_ordering_cost
            
            # Calculate stockout probability
            demand_during_lead_time = product['demand_mean'] * product['lead_time']
            std_during_lead_time = product['demand_std'] * np.sqrt(product['lead_time'])
            
            if std_during_lead_time > 0:
                z_score = (decision.reorder_point - demand_during_lead_time) / std_during_lead_time
                stockout_prob = 1 - self._normal_cdf(z_score)
            else:
                stockout_prob = 0 if decision.reorder_point >= demand_during_lead_time else 1
            
            total_stockout_prob += stockout_prob
            
            # Calculate customer satisfaction (based on service level achievement)
            satisfaction = min(decision.service_level, 1.0)
            total_satisfaction += satisfaction
        
        # Normalize objectives
        num_products = len(solution.decisions)
        
        return {
            'inventory_cost': total_inventory_cost,
            'stockout_probability': total_stockout_prob / num_products,
            'customer_satisfaction': total_satisfaction / num_products
        }
    
    def _normal_cdf(self, x: float) -> float:
        """Approximate normal CDF"""
        return 0.5 * (1 + np.sign(x) * np.sqrt(1 - np.exp(-2 * x**2 / np.pi)))
    
    def _non_dominated_sort(self, population: List[ParetoSolution]) -> List[List[ParetoSolution]]:
        """Non-dominated sorting (NSGA-II)"""
        fronts = []
        
        # Calculate domination relationships
        for p in population:
            p.dominance_rank = 0
            dominated_solutions = []
            domination_count = 0
            
            for q in population:
                if self._dominates(p, q):
                    dominated_solutions.append(q)
                elif self._dominates(q, p):
                    domination_count += 1
            
            if domination_count == 0:
                p.dominance_rank = 1
                if not fronts:
                    fronts.append([])
                fronts[0].append(p)
        
        # Build subsequent fronts
        front_index = 0
        while front_index < len(fronts) and fronts[front_index]:
            next_front = []
            
            for p in fronts[front_index]:
                for q in population:
                    if hasattr(q, 'domination_count'):
                        q.domination_count -= 1
                        if q.domination_count == 0:
                            q.dominance_rank = front_index + 2
                            next_front.append(q)
            
            if next_front:
                fronts.append(next_front)
            front_index += 1
        
        return fronts
    
    def _dominates(self, sol1: ParetoSolution, sol2: ParetoSolution) -> bool:
        """Check if solution 1 dominates solution 2"""
        better_in_any = False
        
        for obj in self.objectives:
            val1 = sol1.objectives.get(obj.name, 0)
            val2 = sol2.objectives.get(obj.name, 0)
            
            if obj.minimize:
                if val1 > val2:
                    return False
                elif val1 < val2:
                    better_in_any = True
            else:
                if val1 < val2:
                    return False
                elif val1 > val2:
                    better_in_any = True
        
        return better_in_any
    
    def _assign_crowding_distance(self, front: List[ParetoSolution]) -> None:
        """Assign crowding distance to solutions in a front"""
        if len(front) <= 2:
            for sol in front:
                sol.crowding_distance = float('inf')
            return
        
        # Initialize distances
        for sol in front:
            sol.crowding_distance = 0
        
        # Calculate for each objective
        for obj in self.objectives:
            # Sort by objective value
            front.sort(key=lambda x: x.objectives.get(obj.name, 0))
            
            # Boundary solutions get infinite distance
            front[0].crowding_distance = float('inf')
            front[-1].crowding_distance = float('inf')
            
            # Calculate distances for intermediate solutions
            obj_range = (front[-1].objectives.get(obj.name, 0) - 
                        front[0].objectives.get(obj.name, 0))
            
            if obj_range > 0:
                for i in range(1, len(front) - 1):
                    distance = (front[i + 1].objectives.get(obj.name, 0) - 
                              front[i - 1].objectives.get(obj.name, 0)) / obj_range
                    front[i].crowding_distance += distance
    
    def _create_next_generation(
        self, 
        population: List[ParetoSolution], 
        fronts: List[List[ParetoSolution]]
    ) -> List[ParetoSolution]:
        """Create next generation using tournament selection"""
        new_population = []
        
        # Elite selection from fronts
        for front in fronts:
            if len(new_population) + len(front) <= self.population_size:
                new_population.extend(front)
            else:
                # Sort by crowding distance and select best
                front.sort(key=lambda x: x.crowding_distance, reverse=True)
                remaining = self.population_size - len(new_population)
                new_population.extend(front[:remaining])
                break
        
        return new_population
    
    def _evaluate_pareto_solutions(
        self, 
        pareto_front: List[ParetoSolution]
    ) -> List[ParetoSolution]:
        """Evaluate and rank Pareto solutions"""
        for solution in pareto_front:
            # Calculate weighted score for ranking
            weighted_score = 0
            for obj in self.objectives:
                value = solution.objectives.get(obj.name, 0)
                normalized_value = self._normalize_objective_value(obj.name, value)
                
                if obj.minimize:
                    weighted_score += obj.weight * (1 - normalized_value)
                else:
                    weighted_score += obj.weight * normalized_value
            
            solution.weighted_score = weighted_score
        
        # Sort by weighted score
        pareto_front.sort(key=lambda x: getattr(x, 'weighted_score', 0), reverse=True)
        
        return pareto_front
    
    def _normalize_objective_value(self, obj_name: str, value: float) -> float:
        """Normalize objective value to [0, 1] range"""
        # This would use historical data to normalize
        # For now, using simple normalization
        if obj_name == 'inventory_cost':
            return min(value / 100000, 1.0)  # Normalize by $100k
        elif obj_name == 'stockout_probability':
            return min(value, 1.0)
        elif obj_name == 'customer_satisfaction':
            return min(value, 1.0)
        return value
    
    def get_recommended_solution(self) -> Optional[ParetoSolution]:
        """Get the recommended solution from Pareto front"""
        if not self.pareto_solutions:
            return None
        
        # Return the solution with highest weighted score
        return self.pareto_solutions[0]
    
    def get_solution_trade_offs(self) -> Dict[str, Any]:
        """Analyze trade-offs between solutions"""
        if len(self.pareto_solutions) < 2:
            return {}
        
        trade_offs = {}
        
        for i, obj in enumerate(self.objectives):
            values = [sol.objectives.get(obj.name, 0) for sol in self.pareto_solutions]
            trade_offs[obj.name] = {
                'min': min(values),
                'max': max(values),
                'range': max(values) - min(values),
                'std': np.std(values)
            }
        
        return trade_offs
    
    async def generate_optimization_report(self) -> Dict[str, Any]:
        """Generate comprehensive optimization report"""
        try:
            if not self.pareto_solutions:
                return {"error": "No optimization results available"}
            
            recommended_solution = self.get_recommended_solution()
            trade_offs = self.get_solution_trade_offs()
            
            # Calculate improvement metrics
            baseline_objectives = {
                'inventory_cost': 50000,  # Baseline values
                'stockout_probability': 0.15,
                'customer_satisfaction': 0.80
            }
            
            improvements = {}
            if recommended_solution:
                for obj_name, baseline_value in baseline_objectives.items():
                    current_value = recommended_solution.objectives.get(obj_name, baseline_value)
                    obj = next((o for o in self.objectives if o.name == obj_name), None)
                    
                    if obj:
                        if obj.minimize:
                            improvement = (baseline_value - current_value) / baseline_value * 100
                        else:
                            improvement = (current_value - baseline_value) / baseline_value * 100
                        improvements[obj_name] = improvement
            
            report = {
                "optimization_summary": {
                    "total_solutions": len(self.pareto_solutions),
                    "objectives_optimized": len(self.objectives),
                    "optimization_date": datetime.now().isoformat()
                },
                "recommended_solution": {
                    "objectives": recommended_solution.objectives if recommended_solution else {},
                    "num_products": len(recommended_solution.decisions) if recommended_solution else 0
                },
                "improvements": improvements,
                "trade_offs": trade_offs,
                "pareto_front_size": len(self.pareto_solutions)
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating optimization report: {e}")
            return {"error": str(e)}


class InventoryOptimizationEngine:
    """
    High-level interface for inventory optimization
    """
    
    def __init__(self):
        self.optimizer = MultiObjectiveOptimizer()
        self.last_optimization = None
        
    async def optimize_system(self, inventory_data: pd.DataFrame) -> Dict[str, Any]:
        """Optimize the entire inventory system"""
        try:
            logger.info("🎯 Starting system-wide inventory optimization...")
            
            # Run multi-objective optimization
            solutions = await self.optimizer.optimize_inventory_policies(inventory_data)
            
            # Generate recommendations
            report = await self.optimizer.generate_optimization_report()
            
            # Store results
            self.last_optimization = {
                "timestamp": datetime.now(),
                "solutions": solutions,
                "report": report
            }
            
            logger.info("✅ System optimization completed successfully")
            
            return report
            
        except Exception as e:
            logger.error(f"Error in system optimization: {e}")
            return {"error": str(e)}
    
    def get_optimization_insights(self) -> Dict[str, Any]:
        """Get insights from the latest optimization"""
        if not self.last_optimization:
            return {"message": "No optimization results available"}
        
        return {
            "last_run": self.last_optimization["timestamp"].isoformat(),
            "recommendations": self.last_optimization["report"],
            "status": "completed"
        }