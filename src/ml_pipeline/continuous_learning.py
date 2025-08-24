"""
Continuous Learning ML Pipeline with A/B Testing
Advanced system for automated model improvement and experimentation
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import asyncio
import json
import pickle
import hashlib
from pathlib import Path
import mlflow
import mlflow.sklearn
import mlflow.pytorch
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

from loguru import logger


@dataclass
class ModelMetrics:
    """Model performance metrics"""
    model_id: str
    model_name: str
    version: str
    accuracy: float
    mae: float
    mse: float
    r2_score: float
    training_time: float
    prediction_time: float
    data_size: int
    feature_count: int
    timestamp: datetime


@dataclass
class ABTestConfig:
    """A/B test configuration"""
    test_id: str
    test_name: str
    description: str
    model_a: str
    model_b: str
    traffic_split: float  # Percentage of traffic for model B
    success_metric: str
    minimum_sample_size: int
    max_duration_days: int
    significance_level: float
    start_date: datetime
    end_date: Optional[datetime] = None


@dataclass
class ABTestResult:
    """A/B test results"""
    test_id: str
    model_a_performance: Dict[str, float]
    model_b_performance: Dict[str, float]
    statistical_significance: bool
    p_value: float
    confidence_interval: Tuple[float, float]
    sample_size_a: int
    sample_size_b: int
    winner: str
    improvement: float
    recommendation: str


class ModelRegistry:
    """Model versioning and registry system"""
    
    def __init__(self, registry_path: str = "models/registry"):
        self.registry_path = Path(registry_path)
        self.registry_path.mkdir(parents=True, exist_ok=True)
        
        self.models = {}
        self.model_metadata = {}
        self.load_registry()
        
        logger.info(f"📚 Model Registry initialized at {registry_path}")
    
    def register_model(
        self, 
        model: Any, 
        model_name: str, 
        metrics: ModelMetrics,
        metadata: Dict[str, Any] = None
    ) -> str:
        """Register a new model version"""
        try:
            # Generate version ID
            version_id = self._generate_version_id(model_name, metrics)
            
            # Save model
            model_path = self.registry_path / f"{model_name}_{version_id}.pkl"
            with open(model_path, 'wb') as f:
                pickle.dump(model, f)
            
            # Store metrics and metadata
            self.models[version_id] = {
                'model_name': model_name,
                'model_path': str(model_path),
                'metrics': asdict(metrics),
                'metadata': metadata or {},
                'registered_at': datetime.now().isoformat()
            }
            
            # Save registry
            self.save_registry()
            
            logger.info(f"✅ Model registered: {model_name} v{version_id}")
            return version_id
            
        except Exception as e:
            logger.error(f"Error registering model: {e}")
            return ""
    
    def load_model(self, version_id: str) -> Optional[Any]:
        """Load a model by version ID"""
        try:
            if version_id not in self.models:
                logger.error(f"Model version {version_id} not found")
                return None
            
            model_path = self.models[version_id]['model_path']
            with open(model_path, 'rb') as f:
                model = pickle.load(f)
            
            return model
            
        except Exception as e:
            logger.error(f"Error loading model {version_id}: {e}")
            return None
    
    def get_best_model(self, model_name: str, metric: str = 'r2_score') -> Optional[str]:
        """Get the best model version based on a metric"""
        model_versions = [
            (vid, data) for vid, data in self.models.items()
            if data['model_name'] == model_name
        ]
        
        if not model_versions:
            return None
        
        # Sort by metric (assuming higher is better for r2_score, lower for mae/mse)
        reverse_sort = metric in ['r2_score', 'accuracy']
        best_version = max(
            model_versions,
            key=lambda x: x[1]['metrics'].get(metric, 0 if reverse_sort else float('inf'))
        )
        
        return best_version[0]
    
    def _generate_version_id(self, model_name: str, metrics: ModelMetrics) -> str:
        """Generate a unique version ID"""
        content = f"{model_name}_{metrics.timestamp}_{metrics.r2_score}"
        return hashlib.md5(content.encode()).hexdigest()[:8]
    
    def save_registry(self) -> None:
        """Save registry to disk"""
        registry_file = self.registry_path / "registry.json"
        with open(registry_file, 'w') as f:
            json.dump(self.models, f, indent=2, default=str)
    
    def load_registry(self) -> None:
        """Load registry from disk"""
        registry_file = self.registry_path / "registry.json"
        if registry_file.exists():
            with open(registry_file, 'r') as f:
                self.models = json.load(f)


class ModelTrainer:
    """Automated model training and evaluation"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.scaler = StandardScaler()
        
        # Training parameters
        self.train_test_split_ratio = self.config.get('train_test_split', 0.8)
        self.cross_validation_folds = self.config.get('cv_folds', 5)
        self.early_stopping_patience = self.config.get('early_stopping', 10)
        
        logger.info("🎯 Model Trainer initialized")
    
    async def train_model(
        self, 
        model_class: Any,
        X: np.ndarray,
        y: np.ndarray,
        model_params: Dict[str, Any] = None,
        model_name: str = "unknown"
    ) -> Tuple[Any, ModelMetrics]:
        """Train a model and return metrics"""
        try:
            start_time = datetime.now()
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=1-self.train_test_split_ratio, random_state=42
            )
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Initialize and train model
            model_params = model_params or {}
            model = model_class(**model_params)
            
            # Fit model
            model.fit(X_train_scaled, y_train)
            
            # Make predictions
            pred_start = datetime.now()
            y_pred = model.predict(X_test_scaled)
            prediction_time = (datetime.now() - pred_start).total_seconds()
            
            # Calculate metrics
            training_time = (datetime.now() - start_time).total_seconds()
            
            metrics = ModelMetrics(
                model_id=self._generate_model_id(model_name),
                model_name=model_name,
                version="1.0",
                accuracy=self._calculate_accuracy(y_test, y_pred),
                mae=mean_absolute_error(y_test, y_pred),
                mse=mean_squared_error(y_test, y_pred),
                r2_score=r2_score(y_test, y_pred),
                training_time=training_time,
                prediction_time=prediction_time,
                data_size=len(X),
                feature_count=X.shape[1],
                timestamp=datetime.now()
            )
            
            logger.info(f"✅ Model {model_name} trained - R²: {metrics.r2_score:.3f}")
            
            return model, metrics
            
        except Exception as e:
            logger.error(f"Error training model {model_name}: {e}")
            raise
    
    def _calculate_accuracy(self, y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Calculate accuracy for regression (1 - normalized RMSE)"""
        rmse = np.sqrt(mean_squared_error(y_true, y_pred))
        y_range = np.max(y_true) - np.min(y_true)
        
        if y_range == 0:
            return 1.0
        
        normalized_rmse = rmse / y_range
        accuracy = max(0, 1 - normalized_rmse)
        return accuracy
    
    def _generate_model_id(self, model_name: str) -> str:
        """Generate unique model ID"""
        timestamp = datetime.now().isoformat()
        content = f"{model_name}_{timestamp}"
        return hashlib.md5(content.encode()).hexdigest()[:12]


class ABTestManager:
    """A/B testing system for model comparison"""
    
    def __init__(self, storage_path: str = "experiments/ab_tests"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.active_tests: Dict[str, ABTestConfig] = {}
        self.test_results: Dict[str, ABTestResult] = {}
        self.load_tests()
        
        logger.info("🧪 A/B Test Manager initialized")
    
    def create_ab_test(
        self, 
        test_name: str,
        model_a_id: str,
        model_b_id: str,
        traffic_split: float = 0.5,
        success_metric: str = 'r2_score',
        duration_days: int = 30
    ) -> str:
        """Create a new A/B test"""
        try:
            test_id = self._generate_test_id(test_name)
            
            config = ABTestConfig(
                test_id=test_id,
                test_name=test_name,
                description=f"Comparing {model_a_id} vs {model_b_id}",
                model_a=model_a_id,
                model_b=model_b_id,
                traffic_split=traffic_split,
                success_metric=success_metric,
                minimum_sample_size=100,
                max_duration_days=duration_days,
                significance_level=0.05,
                start_date=datetime.now()
            )
            
            self.active_tests[test_id] = config
            self.save_tests()
            
            logger.info(f"🧪 A/B test created: {test_name} ({test_id})")
            return test_id
            
        except Exception as e:
            logger.error(f"Error creating A/B test: {e}")
            return ""
    
    async def evaluate_ab_test(
        self, 
        test_id: str,
        model_a_predictions: List[float],
        model_b_predictions: List[float],
        ground_truth: List[float]
    ) -> ABTestResult:
        """Evaluate A/B test results"""
        try:
            if test_id not in self.active_tests:
                raise ValueError(f"Test {test_id} not found")
            
            config = self.active_tests[test_id]
            
            # Calculate performance metrics for both models
            model_a_metrics = self._calculate_test_metrics(
                model_a_predictions, ground_truth
            )
            model_b_metrics = self._calculate_test_metrics(
                model_b_predictions, ground_truth
            )
            
            # Perform statistical significance test
            metric_name = config.success_metric
            
            if metric_name in model_a_metrics and metric_name in model_b_metrics:
                # For simplicity, using t-test on errors
                errors_a = np.array(model_a_predictions) - np.array(ground_truth)
                errors_b = np.array(model_b_predictions) - np.array(ground_truth)
                
                # Use absolute errors for comparison
                abs_errors_a = np.abs(errors_a)
                abs_errors_b = np.abs(errors_b)
                
                t_stat, p_value = stats.ttest_ind(abs_errors_a, abs_errors_b)
                
                # Determine statistical significance
                is_significant = p_value < config.significance_level
                
                # Calculate confidence interval
                diff_mean = np.mean(abs_errors_b) - np.mean(abs_errors_a)
                diff_std = np.sqrt(np.var(abs_errors_a) + np.var(abs_errors_b))
                
                ci_margin = 1.96 * diff_std  # 95% CI
                confidence_interval = (diff_mean - ci_margin, diff_mean + ci_margin)
                
                # Determine winner
                if is_significant:
                    if model_b_metrics[metric_name] > model_a_metrics[metric_name]:
                        winner = "Model B"
                        improvement = (
                            (model_b_metrics[metric_name] - model_a_metrics[metric_name]) /
                            model_a_metrics[metric_name] * 100
                        )
                    else:
                        winner = "Model A"
                        improvement = (
                            (model_a_metrics[metric_name] - model_b_metrics[metric_name]) /
                            model_b_metrics[metric_name] * 100
                        )
                else:
                    winner = "No significant difference"
                    improvement = 0.0
                
                # Generate recommendation
                if is_significant and winner == "Model B":
                    recommendation = f"Deploy Model B - {improvement:.2f}% improvement"
                elif is_significant and winner == "Model A":
                    recommendation = f"Keep Model A - {improvement:.2f}% better"
                else:
                    recommendation = "Continue with current model - no significant difference"
                
                result = ABTestResult(
                    test_id=test_id,
                    model_a_performance=model_a_metrics,
                    model_b_performance=model_b_metrics,
                    statistical_significance=is_significant,
                    p_value=p_value,
                    confidence_interval=confidence_interval,
                    sample_size_a=len(model_a_predictions),
                    sample_size_b=len(model_b_predictions),
                    winner=winner,
                    improvement=improvement,
                    recommendation=recommendation
                )
                
                # Store result
                self.test_results[test_id] = result
                
                # Mark test as completed
                if test_id in self.active_tests:
                    self.active_tests[test_id].end_date = datetime.now()
                
                self.save_tests()
                
                logger.info(f"🏆 A/B test {test_id} completed - Winner: {winner}")
                
                return result
            
            else:
                raise ValueError(f"Metric {metric_name} not found in test results")
                
        except Exception as e:
            logger.error(f"Error evaluating A/B test {test_id}: {e}")
            raise
    
    def _calculate_test_metrics(
        self, 
        predictions: List[float], 
        ground_truth: List[float]
    ) -> Dict[str, float]:
        """Calculate test metrics for A/B comparison"""
        predictions = np.array(predictions)
        ground_truth = np.array(ground_truth)
        
        return {
            'mae': mean_absolute_error(ground_truth, predictions),
            'mse': mean_squared_error(ground_truth, predictions),
            'rmse': np.sqrt(mean_squared_error(ground_truth, predictions)),
            'r2_score': r2_score(ground_truth, predictions),
            'accuracy': max(0, 1 - np.sqrt(mean_squared_error(ground_truth, predictions)) / 
                          (np.max(ground_truth) - np.min(ground_truth) + 1e-10))
        }
    
    def _generate_test_id(self, test_name: str) -> str:
        """Generate unique test ID"""
        timestamp = datetime.now().isoformat()
        content = f"{test_name}_{timestamp}"
        return hashlib.md5(content.encode()).hexdigest()[:10]
    
    def save_tests(self) -> None:
        """Save tests to disk"""
        # Save active tests
        active_file = self.storage_path / "active_tests.json"
        with open(active_file, 'w') as f:
            json.dump({k: asdict(v) for k, v in self.active_tests.items()}, 
                     f, indent=2, default=str)
        
        # Save test results
        results_file = self.storage_path / "test_results.json"
        with open(results_file, 'w') as f:
            json.dump({k: asdict(v) for k, v in self.test_results.items()}, 
                     f, indent=2, default=str)
    
    def load_tests(self) -> None:
        """Load tests from disk"""
        try:
            # Load active tests
            active_file = self.storage_path / "active_tests.json"
            if active_file.exists():
                with open(active_file, 'r') as f:
                    data = json.load(f)
                    for test_id, config_dict in data.items():
                        # Convert back to ABTestConfig
                        config_dict['start_date'] = datetime.fromisoformat(config_dict['start_date'])
                        if config_dict.get('end_date'):
                            config_dict['end_date'] = datetime.fromisoformat(config_dict['end_date'])
                        self.active_tests[test_id] = ABTestConfig(**config_dict)
            
            # Load test results
            results_file = self.storage_path / "test_results.json"
            if results_file.exists():
                with open(results_file, 'r') as f:
                    data = json.load(f)
                    for test_id, result_dict in data.items():
                        self.test_results[test_id] = ABTestResult(**result_dict)
                        
        except Exception as e:
            logger.error(f"Error loading tests: {e}")


class ContinuousLearningPipeline:
    """
    Main continuous learning pipeline orchestrator
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # Initialize components
        self.model_registry = ModelRegistry()
        self.model_trainer = ModelTrainer(config)
        self.ab_test_manager = ABTestManager()
        
        # Pipeline parameters
        self.retrain_threshold = self.config.get('retrain_threshold', 0.05)  # 5% performance drop
        self.min_data_points = self.config.get('min_data_points', 100)
        self.retrain_frequency_hours = self.config.get('retrain_frequency', 24)
        
        # Tracking
        self.pipeline_metrics = {
            'models_trained': 0,
            'ab_tests_run': 0,
            'successful_deployments': 0,
            'last_retrain': None,
            'pipeline_uptime': datetime.now()
        }
        
        logger.info("🚀 Continuous Learning Pipeline initialized")
    
    async def run_pipeline(
        self, 
        training_data: pd.DataFrame,
        model_configs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Run the complete continuous learning pipeline"""
        try:
            logger.info("🔄 Starting continuous learning pipeline...")
            
            pipeline_results = {
                'trained_models': [],
                'ab_test_results': [],
                'deployed_model': None,
                'pipeline_status': 'success'
            }
            
            # Prepare data
            X, y = self._prepare_training_data(training_data)
            
            if len(X) < self.min_data_points:
                logger.warning(f"Insufficient data points: {len(X)} < {self.min_data_points}")
                return {'pipeline_status': 'insufficient_data'}
            
            # Train multiple models
            trained_models = []
            for config in model_configs:
                model, metrics = await self._train_and_register_model(X, y, config)
                if model is not None:
                    trained_models.append((model, metrics))
                    pipeline_results['trained_models'].append({
                        'model_name': config['name'],
                        'metrics': asdict(metrics)
                    })
            
            if len(trained_models) < 2:
                logger.warning("Need at least 2 models for A/B testing")
                if trained_models:
                    pipeline_results['deployed_model'] = trained_models[0][1].model_id
                return pipeline_results
            
            # Run A/B tests between models
            ab_results = await self._run_ab_tests(trained_models, X, y)
            pipeline_results['ab_test_results'] = ab_results
            
            # Deploy best model
            best_model_id = self._select_best_model(ab_results)
            if best_model_id:
                pipeline_results['deployed_model'] = best_model_id
                self.pipeline_metrics['successful_deployments'] += 1
            
            # Update pipeline metrics
            self.pipeline_metrics['last_retrain'] = datetime.now()
            
            logger.info("✅ Continuous learning pipeline completed successfully")
            
            return pipeline_results
            
        except Exception as e:
            logger.error(f"Error in continuous learning pipeline: {e}")
            return {'pipeline_status': 'error', 'error': str(e)}
    
    def _prepare_training_data(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare training data for ML models"""
        try:
            # Feature engineering
            feature_columns = []
            
            # Numerical features
            numerical_cols = data.select_dtypes(include=[np.number]).columns
            for col in numerical_cols:
                if col not in ['Product ID', 'Store ID'] and 'Sales Quantity' not in col:
                    feature_columns.append(col)
            
            # Add basic features if none available
            if not feature_columns:
                if 'Price' in data.columns:
                    feature_columns.append('Price')
                else:
                    # Create dummy features
                    data['dummy_feature'] = np.random.random(len(data))
                    feature_columns.append('dummy_feature')
            
            # Target variable
            target_column = 'Sales Quantity'
            if target_column not in data.columns:
                raise ValueError(f"Target column '{target_column}' not found")
            
            # Extract features and target
            X = data[feature_columns].fillna(0).values
            y = data[target_column].fillna(0).values
            
            logger.info(f"📊 Prepared data: {X.shape[0]} samples, {X.shape[1]} features")
            
            return X, y
            
        except Exception as e:
            logger.error(f"Error preparing training data: {e}")
            return np.array([]), np.array([])
    
    async def _train_and_register_model(
        self, 
        X: np.ndarray, 
        y: np.ndarray, 
        config: Dict[str, Any]
    ) -> Tuple[Optional[Any], Optional[ModelMetrics]]:
        """Train and register a single model"""
        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.linear_model import LinearRegression
            from sklearn.ensemble import GradientBoostingRegressor
            
            # Model mapping
            model_classes = {
                'random_forest': RandomForestRegressor,
                'linear_regression': LinearRegression,
                'gradient_boosting': GradientBoostingRegressor
            }
            
            model_class = model_classes.get(config['type'], RandomForestRegressor)
            model_params = config.get('params', {})
            
            # Train model
            model, metrics = await self.model_trainer.train_model(
                model_class, X, y, model_params, config['name']
            )
            
            # Register model
            version_id = self.model_registry.register_model(
                model, config['name'], metrics, config
            )
            
            # Update metrics
            metrics.model_id = version_id
            self.pipeline_metrics['models_trained'] += 1
            
            return model, metrics
            
        except Exception as e:
            logger.error(f"Error training model {config['name']}: {e}")
            return None, None
    
    async def _run_ab_tests(
        self, 
        models: List[Tuple[Any, ModelMetrics]], 
        X: np.ndarray, 
        y: np.ndarray
    ) -> List[Dict[str, Any]]:
        """Run A/B tests between models"""
        ab_results = []
        
        try:
            # Test all pairs of models
            for i in range(len(models)):
                for j in range(i + 1, len(models)):
                    model_a, metrics_a = models[i]
                    model_b, metrics_b = models[j]
                    
                    # Create test split for evaluation
                    X_test = X[:50]  # Use subset for testing
                    y_test = y[:50]
                    
                    # Get predictions
                    X_test_scaled = self.model_trainer.scaler.transform(X_test)
                    
                    pred_a = model_a.predict(X_test_scaled)
                    pred_b = model_b.predict(X_test_scaled)
                    
                    # Create and run A/B test
                    test_id = self.ab_test_manager.create_ab_test(
                        f"{metrics_a.model_name}_vs_{metrics_b.model_name}",
                        metrics_a.model_id,
                        metrics_b.model_id
                    )
                    
                    # Evaluate test
                    result = await self.ab_test_manager.evaluate_ab_test(
                        test_id, pred_a.tolist(), pred_b.tolist(), y_test.tolist()
                    )
                    
                    ab_results.append({
                        'test_id': test_id,
                        'model_a': metrics_a.model_name,
                        'model_b': metrics_b.model_name,
                        'winner': result.winner,
                        'improvement': result.improvement,
                        'p_value': result.p_value,
                        'recommendation': result.recommendation
                    })
                    
                    self.pipeline_metrics['ab_tests_run'] += 1
            
            return ab_results
            
        except Exception as e:
            logger.error(f"Error running A/B tests: {e}")
            return []
    
    def _select_best_model(self, ab_results: List[Dict[str, Any]]) -> Optional[str]:
        """Select the best model based on A/B test results"""
        try:
            if not ab_results:
                return None
            
            # Find the model that wins most tests
            model_scores = {}
            
            for result in ab_results:
                winner = result['winner']
                if winner != "No significant difference":
                    model_name = winner.replace("Model ", "").replace("A", result['model_a']).replace("B", result['model_b'])
                    if "Model A" in winner:
                        model_name = result['model_a']
                    elif "Model B" in winner:
                        model_name = result['model_b']
                    
                    if model_name not in model_scores:
                        model_scores[model_name] = 0
                    model_scores[model_name] += 1
            
            if model_scores:
                best_model = max(model_scores.items(), key=lambda x: x[1])[0]
                return self.model_registry.get_best_model(best_model)
            
            return None
            
        except Exception as e:
            logger.error(f"Error selecting best model: {e}")
            return None
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current pipeline status and metrics"""
        return {
            'pipeline_metrics': self.pipeline_metrics,
            'active_models': len(self.model_registry.models),
            'active_ab_tests': len(self.ab_test_manager.active_tests),
            'completed_ab_tests': len(self.ab_test_manager.test_results),
            'uptime_hours': (datetime.now() - self.pipeline_metrics['pipeline_uptime']).total_seconds() / 3600
        }
    
    async def should_retrain(self, current_performance: float, baseline_performance: float) -> bool:
        """Determine if model should be retrained"""
        # Check performance degradation
        if baseline_performance > 0:
            performance_drop = (baseline_performance - current_performance) / baseline_performance
            if performance_drop > self.retrain_threshold:
                logger.info(f"Performance drop detected: {performance_drop:.3f} > {self.retrain_threshold}")
                return True
        
        # Check time since last retrain
        if self.pipeline_metrics['last_retrain']:
            hours_since_retrain = (datetime.now() - self.pipeline_metrics['last_retrain']).total_seconds() / 3600
            if hours_since_retrain > self.retrain_frequency_hours:
                logger.info(f"Time-based retrain triggered: {hours_since_retrain:.1f}h > {self.retrain_frequency_hours}h")
                return True
        
        return False