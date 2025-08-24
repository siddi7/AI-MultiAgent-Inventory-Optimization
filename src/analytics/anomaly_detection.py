"""
Advanced Anomaly Detection System for Inventory Management
Multi-method approach using statistical, ML, and deep learning techniques
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import asyncio
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import DBSCAN
from scipy import stats
from scipy.signal import find_peaks
import warnings
warnings.filterwarnings('ignore')

from loguru import logger


@dataclass
class AnomalyEvent:
    """Anomaly event data structure"""
    timestamp: datetime
    product_id: int
    store_id: Optional[int]
    anomaly_type: str
    severity: str  # 'low', 'medium', 'high', 'critical'
    confidence: float
    description: str
    affected_metrics: List[str]
    recommended_actions: List[str]
    baseline_value: float
    anomaly_value: float


@dataclass
class AnomalyPattern:
    """Detected anomaly pattern"""
    pattern_id: str
    pattern_type: str
    frequency: str
    description: str
    affected_products: List[int]
    confidence: float
    trend_direction: str


class StatisticalAnomalyDetector:
    """Statistical methods for anomaly detection"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.z_threshold = self.config.get('z_threshold', 3.0)
        self.iqr_multiplier = self.config.get('iqr_multiplier', 1.5)
        self.window_size = self.config.get('window_size', 30)
        
    def detect_statistical_anomalies(
        self, 
        data: pd.Series, 
        method: str = 'z_score'
    ) -> List[int]:
        """Detect anomalies using statistical methods"""
        anomalies = []
        
        if method == 'z_score':
            anomalies = self._z_score_detection(data)
        elif method == 'iqr':
            anomalies = self._iqr_detection(data)
        elif method == 'modified_z_score':
            anomalies = self._modified_z_score_detection(data)
        elif method == 'grubbs':
            anomalies = self._grubbs_test(data)
        
        return anomalies
    
    def _z_score_detection(self, data: pd.Series) -> List[int]:
        """Z-score based anomaly detection"""
        z_scores = np.abs(stats.zscore(data.dropna()))
        anomaly_indices = np.where(z_scores > self.z_threshold)[0]
        return data.index[anomaly_indices].tolist()
    
    def _iqr_detection(self, data: pd.Series) -> List[int]:
        """IQR based anomaly detection"""
        Q1 = data.quantile(0.25)
        Q3 = data.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - self.iqr_multiplier * IQR
        upper_bound = Q3 + self.iqr_multiplier * IQR
        
        anomaly_mask = (data < lower_bound) | (data > upper_bound)
        return data[anomaly_mask].index.tolist()
    
    def _modified_z_score_detection(self, data: pd.Series) -> List[int]:
        """Modified Z-score using median absolute deviation"""
        median = data.median()
        mad = np.median(np.abs(data - median))
        
        if mad == 0:
            return []
        
        modified_z_scores = 0.6745 * (data - median) / mad
        anomaly_mask = np.abs(modified_z_scores) > 3.5
        return data[anomaly_mask].index.tolist()
    
    def _grubbs_test(self, data: pd.Series) -> List[int]:
        """Grubbs test for outliers"""
        data_clean = data.dropna()
        if len(data_clean) < 3:
            return []
        
        anomalies = []
        while True:
            mean = data_clean.mean()
            std = data_clean.std()
            
            if std == 0:
                break
            
            # Calculate Grubbs statistic
            abs_deviations = np.abs(data_clean - mean)
            max_deviation_idx = abs_deviations.idxmax()
            max_deviation = abs_deviations.max()
            
            G = max_deviation / std
            
            # Critical value for alpha = 0.05
            n = len(data_clean)
            t_critical = stats.t.ppf(0.975, n - 2)
            G_critical = ((n - 1) * np.sqrt(t_critical**2)) / np.sqrt(n * (n - 2 + t_critical**2))
            
            if G > G_critical:
                anomalies.append(max_deviation_idx)
                data_clean = data_clean.drop(max_deviation_idx)
            else:
                break
        
        return anomalies


class MLAnomalyDetector:
    """Machine Learning based anomaly detection"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.isolation_forest = None
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=0.95)
        self.dbscan = None
        
    def fit_models(self, data: pd.DataFrame) -> None:
        """Fit ML models on training data"""
        try:
            # Prepare features
            features = self._prepare_features(data)
            
            if len(features) == 0:
                logger.warning("No features available for ML model training")
                return
            
            # Scale features
            scaled_features = self.scaler.fit_transform(features)
            
            # Apply PCA for dimensionality reduction
            if scaled_features.shape[1] > 1:
                pca_features = self.pca.fit_transform(scaled_features)
            else:
                pca_features = scaled_features
            
            # Fit Isolation Forest
            self.isolation_forest = IsolationForest(
                contamination=0.1,
                random_state=42,
                n_estimators=100
            )
            self.isolation_forest.fit(pca_features)
            
            # Fit DBSCAN for cluster-based anomaly detection
            self.dbscan = DBSCAN(eps=0.5, min_samples=5)
            self.dbscan.fit(pca_features)
            
            logger.info("✅ ML anomaly detection models fitted successfully")
            
        except Exception as e:
            logger.error(f"Error fitting ML models: {e}")
    
    def detect_ml_anomalies(self, data: pd.DataFrame) -> List[int]:
        """Detect anomalies using ML models"""
        try:
            if self.isolation_forest is None:
                logger.warning("ML models not fitted. Fitting on current data...")
                self.fit_models(data)
            
            # Prepare features
            features = self._prepare_features(data)
            
            if len(features) == 0:
                return []
            
            # Scale and transform features
            scaled_features = self.scaler.transform(features)
            
            if hasattr(self.pca, 'components_'):
                pca_features = self.pca.transform(scaled_features)
            else:
                pca_features = scaled_features
            
            # Detect anomalies with Isolation Forest
            anomaly_scores = self.isolation_forest.decision_function(pca_features)
            anomaly_predictions = self.isolation_forest.predict(pca_features)
            
            # Get anomaly indices
            anomaly_indices = np.where(anomaly_predictions == -1)[0]
            
            return data.index[anomaly_indices].tolist()
            
        except Exception as e:
            logger.error(f"Error detecting ML anomalies: {e}")
            return []
    
    def _prepare_features(self, data: pd.DataFrame) -> np.ndarray:
        """Prepare features for ML models"""
        feature_columns = []
        
        # Numerical features
        numerical_cols = data.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            if col not in ['Date', 'Product ID', 'Store ID']:
                feature_columns.append(col)
        
        if not feature_columns:
            # Create basic features if none available
            if 'Sales Quantity' in data.columns:
                return data[['Sales Quantity']].fillna(0).values
            else:
                return np.array([]).reshape(0, 0)
        
        features = data[feature_columns].fillna(0).values
        return features


class TimeSeriesAnomalyDetector:
    """Time series specific anomaly detection"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.seasonality_period = self.config.get('seasonality_period', 7)
        self.trend_window = self.config.get('trend_window', 30)
        
    def detect_time_series_anomalies(
        self, 
        data: pd.Series, 
        timestamps: pd.Series
    ) -> List[Tuple[int, str]]:
        """Detect time series specific anomalies"""
        anomalies = []
        
        # Sort by timestamp
        sorted_data = pd.DataFrame({'timestamp': timestamps, 'value': data})
        sorted_data = sorted_data.sort_values('timestamp')
        
        # Detect different types of anomalies
        level_shifts = self._detect_level_shifts(sorted_data['value'])
        trend_changes = self._detect_trend_changes(sorted_data['value'])
        seasonal_anomalies = self._detect_seasonal_anomalies(sorted_data['value'])
        spikes = self._detect_spikes(sorted_data['value'])
        
        # Combine results
        for idx in level_shifts:
            anomalies.append((idx, 'level_shift'))
        
        for idx in trend_changes:
            anomalies.append((idx, 'trend_change'))
        
        for idx in seasonal_anomalies:
            anomalies.append((idx, 'seasonal_anomaly'))
        
        for idx in spikes:
            anomalies.append((idx, 'spike'))
        
        return anomalies
    
    def _detect_level_shifts(self, data: pd.Series) -> List[int]:
        """Detect sudden level shifts in time series"""
        anomalies = []
        window = 10
        
        if len(data) < window * 2:
            return anomalies
        
        for i in range(window, len(data) - window):
            before_mean = data[i-window:i].mean()
            after_mean = data[i:i+window].mean()
            
            # Check for significant level shift
            if abs(after_mean - before_mean) > 2 * data.std():
                anomalies.append(i)
        
        return anomalies
    
    def _detect_trend_changes(self, data: pd.Series) -> List[int]:
        """Detect sudden trend changes"""
        anomalies = []
        window = self.trend_window
        
        if len(data) < window * 2:
            return anomalies
        
        # Calculate rolling trends
        trends = []
        for i in range(window, len(data) - window):
            before_trend = np.polyfit(range(window), data[i-window:i], 1)[0]
            after_trend = np.polyfit(range(window), data[i:i+window], 1)[0]
            
            trend_change = abs(after_trend - before_trend)
            trends.append((i, trend_change))
        
        # Find significant trend changes
        if trends:
            trend_values = [t[1] for t in trends]
            threshold = np.mean(trend_values) + 2 * np.std(trend_values)
            
            anomalies = [t[0] for t in trends if t[1] > threshold]
        
        return anomalies
    
    def _detect_seasonal_anomalies(self, data: pd.Series) -> List[int]:
        """Detect anomalies in seasonal patterns"""
        anomalies = []
        period = self.seasonality_period
        
        if len(data) < period * 3:
            return anomalies
        
        # Calculate seasonal baseline
        seasonal_data = []
        for i in range(period):
            seasonal_values = []
            for j in range(i, len(data), period):
                seasonal_values.append(data.iloc[j])
            
            if len(seasonal_values) >= 3:
                seasonal_baseline = np.median(seasonal_values)
                seasonal_std = np.std(seasonal_values)
                seasonal_data.append((seasonal_baseline, seasonal_std))
            else:
                seasonal_data.append((data.iloc[i], 0))
        
        # Detect seasonal anomalies
        for i in range(len(data)):
            seasonal_idx = i % period
            if seasonal_idx < len(seasonal_data):
                baseline, std = seasonal_data[seasonal_idx]
                if std > 0 and abs(data.iloc[i] - baseline) > 2 * std:
                    anomalies.append(i)
        
        return anomalies
    
    def _detect_spikes(self, data: pd.Series) -> List[int]:
        """Detect sudden spikes in data"""
        # Use scipy's find_peaks for spike detection
        spikes_pos, _ = find_peaks(data, height=data.mean() + 2*data.std())
        spikes_neg, _ = find_peaks(-data, height=-data.mean() + 2*data.std())
        
        all_spikes = list(spikes_pos) + list(spikes_neg)
        return all_spikes


class InventoryAnomalyDetectionSystem:
    """
    Comprehensive anomaly detection system for inventory management
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # Initialize detectors
        self.statistical_detector = StatisticalAnomalyDetector(config)
        self.ml_detector = MLAnomalyDetector(config)
        self.ts_detector = TimeSeriesAnomalyDetector(config)
        
        # Anomaly storage
        self.detected_anomalies: List[AnomalyEvent] = []
        self.anomaly_patterns: List[AnomalyPattern] = []
        
        # Performance metrics
        self.detection_metrics = {
            'total_anomalies_detected': 0,
            'false_positive_rate': 0.0,
            'detection_accuracy': 0.0,
            'last_detection_time': None
        }
        
        logger.info("🔍 Inventory Anomaly Detection System initialized")
    
    async def detect_anomalies(
        self, 
        data: pd.DataFrame,
        detection_types: List[str] = None
    ) -> List[AnomalyEvent]:
        """
        Comprehensive anomaly detection across multiple methods
        """
        try:
            logger.info("🔍 Starting comprehensive anomaly detection...")
            
            detection_types = detection_types or ['statistical', 'ml', 'time_series']
            anomalies = []
            
            # Prepare data for different detection methods
            for product_id in data['Product ID'].unique()[:10]:  # Limit for demo
                product_data = data[data['Product ID'] == product_id].copy()
                
                if len(product_data) < 5:
                    continue
                
                # Statistical anomaly detection
                if 'statistical' in detection_types:
                    statistical_anomalies = await self._detect_statistical_anomalies(
                        product_data, product_id
                    )
                    anomalies.extend(statistical_anomalies)
                
                # ML-based anomaly detection
                if 'ml' in detection_types:
                    ml_anomalies = await self._detect_ml_anomalies(
                        product_data, product_id
                    )
                    anomalies.extend(ml_anomalies)
                
                # Time series anomaly detection
                if 'time_series' in detection_types:
                    ts_anomalies = await self._detect_time_series_anomalies(
                        product_data, product_id
                    )
                    anomalies.extend(ts_anomalies)
            
            # Remove duplicates and rank by severity
            unique_anomalies = self._consolidate_anomalies(anomalies)
            
            # Store results
            self.detected_anomalies.extend(unique_anomalies)
            self.detection_metrics['total_anomalies_detected'] = len(self.detected_anomalies)
            self.detection_metrics['last_detection_time'] = datetime.now()
            
            logger.info(f"✅ Detected {len(unique_anomalies)} anomalies")
            
            return unique_anomalies
            
        except Exception as e:
            logger.error(f"Error in anomaly detection: {e}")
            return []
    
    async def _detect_statistical_anomalies(
        self, 
        product_data: pd.DataFrame, 
        product_id: int
    ) -> List[AnomalyEvent]:
        """Detect statistical anomalies for a product"""
        anomalies = []
        
        try:
            # Detect anomalies in sales quantity
            if 'Sales Quantity' in product_data.columns:
                sales_series = product_data['Sales Quantity']
                
                # Try different statistical methods
                methods = ['z_score', 'iqr', 'modified_z_score']
                
                for method in methods:
                    anomaly_indices = self.statistical_detector.detect_statistical_anomalies(
                        sales_series, method
                    )
                    
                    for idx in anomaly_indices:
                        if idx in product_data.index:
                            row = product_data.loc[idx]
                            
                            anomaly = AnomalyEvent(
                                timestamp=datetime.now(),
                                product_id=product_id,
                                store_id=row.get('Store ID'),
                                anomaly_type=f'statistical_{method}',
                                severity=self._calculate_severity(
                                    row['Sales Quantity'], 
                                    sales_series.mean(),
                                    sales_series.std()
                                ),
                                confidence=0.8,
                                description=f"Statistical anomaly detected using {method}",
                                affected_metrics=['Sales Quantity'],
                                recommended_actions=self._get_recommended_actions('statistical'),
                                baseline_value=sales_series.mean(),
                                anomaly_value=row['Sales Quantity']
                            )
                            anomalies.append(anomaly)
        
        except Exception as e:
            logger.error(f"Error in statistical anomaly detection: {e}")
        
        return anomalies
    
    async def _detect_ml_anomalies(
        self, 
        product_data: pd.DataFrame, 
        product_id: int
    ) -> List[AnomalyEvent]:
        """Detect ML-based anomalies for a product"""
        anomalies = []
        
        try:
            # Fit and detect using ML models
            anomaly_indices = self.ml_detector.detect_ml_anomalies(product_data)
            
            for idx in anomaly_indices:
                if idx in product_data.index:
                    row = product_data.loc[idx]
                    
                    anomaly = AnomalyEvent(
                        timestamp=datetime.now(),
                        product_id=product_id,
                        store_id=row.get('Store ID'),
                        anomaly_type='ml_isolation_forest',
                        severity=self._calculate_ml_severity(row),
                        confidence=0.75,
                        description="ML-based anomaly detected using Isolation Forest",
                        affected_metrics=['Sales Quantity', 'Price'],
                        recommended_actions=self._get_recommended_actions('ml'),
                        baseline_value=product_data['Sales Quantity'].mean(),
                        anomaly_value=row.get('Sales Quantity', 0)
                    )
                    anomalies.append(anomaly)
        
        except Exception as e:
            logger.error(f"Error in ML anomaly detection: {e}")
        
        return anomalies
    
    async def _detect_time_series_anomalies(
        self, 
        product_data: pd.DataFrame, 
        product_id: int
    ) -> List[AnomalyEvent]:
        """Detect time series anomalies for a product"""
        anomalies = []
        
        try:
            if 'Date' in product_data.columns and 'Sales Quantity' in product_data.columns:
                # Sort by date
                product_data = product_data.sort_values('Date')
                
                # Convert dates
                timestamps = pd.to_datetime(product_data['Date'])
                sales = product_data['Sales Quantity']
                
                # Detect time series anomalies
                ts_anomalies = self.ts_detector.detect_time_series_anomalies(
                    sales, timestamps
                )
                
                for idx, anomaly_type in ts_anomalies:
                    if idx < len(product_data):
                        row = product_data.iloc[idx]
                        
                        anomaly = AnomalyEvent(
                            timestamp=datetime.now(),
                            product_id=product_id,
                            store_id=row.get('Store ID'),
                            anomaly_type=f'time_series_{anomaly_type}',
                            severity=self._calculate_ts_severity(anomaly_type),
                            confidence=0.85,
                            description=f"Time series {anomaly_type} detected",
                            affected_metrics=['Sales Quantity'],
                            recommended_actions=self._get_recommended_actions('time_series'),
                            baseline_value=sales.mean(),
                            anomaly_value=row.get('Sales Quantity', 0)
                        )
                        anomalies.append(anomaly)
        
        except Exception as e:
            logger.error(f"Error in time series anomaly detection: {e}")
        
        return anomalies
    
    def _calculate_severity(self, value: float, mean: float, std: float) -> str:
        """Calculate anomaly severity based on statistical deviation"""
        if std == 0:
            return 'low'
        
        z_score = abs(value - mean) / std
        
        if z_score >= 4:
            return 'critical'
        elif z_score >= 3:
            return 'high'
        elif z_score >= 2:
            return 'medium'
        else:
            return 'low'
    
    def _calculate_ml_severity(self, row: pd.Series) -> str:
        """Calculate ML anomaly severity"""
        # Simple heuristic based on data characteristics
        sales = row.get('Sales Quantity', 0)
        
        if sales == 0:
            return 'critical'  # Zero sales might be critical
        elif sales > 1000:
            return 'high'  # Unusually high sales
        else:
            return 'medium'
    
    def _calculate_ts_severity(self, anomaly_type: str) -> str:
        """Calculate time series anomaly severity"""
        severity_map = {
            'level_shift': 'high',
            'trend_change': 'medium',
            'seasonal_anomaly': 'medium',
            'spike': 'high'
        }
        return severity_map.get(anomaly_type, 'medium')
    
    def _get_recommended_actions(self, detection_type: str) -> List[str]:
        """Get recommended actions based on detection type"""
        actions = {
            'statistical': [
                "Investigate data quality and collection process",
                "Check for external factors affecting sales",
                "Review inventory levels and pricing"
            ],
            'ml': [
                "Perform detailed analysis of affected products",
                "Review supplier performance and lead times",
                "Consider adjusting reorder points"
            ],
            'time_series': [
                "Analyze seasonal patterns and trends",
                "Check for promotional activities impact",
                "Review demand forecasting models"
            ]
        }
        return actions.get(detection_type, ["Further investigation required"])
    
    def _consolidate_anomalies(self, anomalies: List[AnomalyEvent]) -> List[AnomalyEvent]:
        """Remove duplicate anomalies and rank by severity"""
        # Simple deduplication based on product_id and timestamp proximity
        unique_anomalies = []
        seen = set()
        
        # Sort by severity (critical first)
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        anomalies.sort(key=lambda x: severity_order.get(x.severity, 3))
        
        for anomaly in anomalies:
            key = (anomaly.product_id, anomaly.store_id, anomaly.anomaly_type)
            if key not in seen:
                unique_anomalies.append(anomaly)
                seen.add(key)
        
        return unique_anomalies
    
    def get_anomaly_summary(self) -> Dict[str, Any]:
        """Get summary of detected anomalies"""
        if not self.detected_anomalies:
            return {"message": "No anomalies detected"}
        
        # Count by severity
        severity_counts = {}
        for anomaly in self.detected_anomalies:
            severity_counts[anomaly.severity] = severity_counts.get(anomaly.severity, 0) + 1
        
        # Count by type
        type_counts = {}
        for anomaly in self.detected_anomalies:
            type_counts[anomaly.anomaly_type] = type_counts.get(anomaly.anomaly_type, 0) + 1
        
        # Recent anomalies (last 24 hours)
        recent_cutoff = datetime.now() - timedelta(hours=24)
        recent_anomalies = [
            a for a in self.detected_anomalies 
            if a.timestamp >= recent_cutoff
        ]
        
        return {
            "total_anomalies": len(self.detected_anomalies),
            "severity_distribution": severity_counts,
            "type_distribution": type_counts,
            "recent_anomalies_24h": len(recent_anomalies),
            "detection_metrics": self.detection_metrics,
            "most_affected_products": self._get_most_affected_products()
        }
    
    def _get_most_affected_products(self) -> List[Dict[str, Any]]:
        """Get products with most anomalies"""
        product_counts = {}
        
        for anomaly in self.detected_anomalies:
            product_id = anomaly.product_id
            if product_id not in product_counts:
                product_counts[product_id] = {
                    'count': 0,
                    'severities': [],
                    'types': []
                }
            
            product_counts[product_id]['count'] += 1
            product_counts[product_id]['severities'].append(anomaly.severity)
            product_counts[product_id]['types'].append(anomaly.anomaly_type)
        
        # Sort by count and return top 10
        sorted_products = sorted(
            product_counts.items(), 
            key=lambda x: x[1]['count'], 
            reverse=True
        )
        
        return [
            {
                'product_id': product_id,
                'anomaly_count': data['count'],
                'severity_distribution': {
                    severity: data['severities'].count(severity)
                    for severity in set(data['severities'])
                }
            }
            for product_id, data in sorted_products[:10]
        ]