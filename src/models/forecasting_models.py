"""
Advanced Forecasting Models for Demand Prediction
LSTM, Transformer, and Seasonal Decomposition models
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import numpy as np
import pandas as pd
from typing import Tuple, Optional, List
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.seasonal import seasonal_decompose
import warnings
warnings.filterwarnings('ignore')


class TimeSeriesDataset(Dataset):
    """Dataset class for time series data"""
    
    def __init__(self, sequences: np.ndarray, targets: np.ndarray):
        self.sequences = torch.FloatTensor(sequences)
        self.targets = torch.FloatTensor(targets)
    
    def __len__(self):
        return len(self.sequences)
    
    def __getitem__(self, idx):
        return self.sequences[idx], self.targets[idx]


class LSTMForecaster(nn.Module):
    """
    LSTM-based demand forecasting model
    """
    
    def __init__(self, input_size: int, hidden_size: int, num_layers: int, 
                 output_size: int, dropout: float = 0.2):
        super(LSTMForecaster, self).__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0,
            batch_first=True
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_size,
            num_heads=8,
            dropout=dropout,
            batch_first=True
        )
        
        # Output layers
        self.fc1 = nn.Linear(hidden_size, hidden_size // 2)
        self.fc2 = nn.Linear(hidden_size // 2, output_size)
        self.dropout = nn.Dropout(dropout)
        self.relu = nn.ReLU()
        
    def forward(self, x):
        batch_size = x.size(0)
        
        # Initialize hidden state
        h0 = torch.zeros(self.num_layers, batch_size, self.hidden_size)
        c0 = torch.zeros(self.num_layers, batch_size, self.hidden_size)
        
        # LSTM forward pass
        lstm_out, _ = self.lstm(x, (h0, c0))
        
        # Apply attention
        attn_out, _ = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Use the last output
        last_output = attn_out[:, -1, :]
        
        # Fully connected layers
        out = self.relu(self.fc1(last_output))
        out = self.dropout(out)
        out = self.fc2(out)
        
        return out
    
    def predict_sequence(self, x: torch.Tensor, steps: int) -> List[float]:
        """Predict multiple steps ahead"""
        self.eval()
        predictions = []
        
        with torch.no_grad():
            current_input = x.clone()
            
            for _ in range(steps):
                pred = self.forward(current_input)
                predictions.append(pred.item())
                
                # Update input for next prediction
                # Shift sequence and add prediction
                new_input = torch.cat([
                    current_input[:, 1:, :],
                    pred.unsqueeze(1).unsqueeze(2)
                ], dim=1)
                current_input = new_input
        
        return predictions


class TransformerForecaster(nn.Module):
    """
    Transformer-based demand forecasting model
    """
    
    def __init__(self, input_dim: int, d_model: int, nhead: int, 
                 num_layers: int, output_dim: int, dropout: float = 0.1):
        super(TransformerForecaster, self).__init__()
        
        self.d_model = d_model
        self.input_projection = nn.Linear(input_dim, d_model)
        
        # Positional encoding
        self.pos_encoding = PositionalEncoding(d_model, dropout)
        
        # Transformer encoder
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=d_model * 4,
            dropout=dropout,
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers)
        
        # Output layers
        self.output_projection = nn.Sequential(
            nn.Linear(d_model, d_model // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(d_model // 2, output_dim)
        )
        
    def forward(self, x):
        # Project input to model dimension
        x = self.input_projection(x)
        
        # Add positional encoding
        x = self.pos_encoding(x)
        
        # Transformer encoding
        transformer_out = self.transformer(x)
        
        # Global average pooling
        pooled = torch.mean(transformer_out, dim=1)
        
        # Output projection
        output = self.output_projection(pooled)
        
        return output


class PositionalEncoding(nn.Module):
    """Positional encoding for transformer"""
    
    def __init__(self, d_model: int, dropout: float = 0.1, max_len: int = 5000):
        super(PositionalEncoding, self).__init__()
        self.dropout = nn.Dropout(p=dropout)
        
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * 
                           (-np.log(10000.0) / d_model))
        
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0).transpose(0, 1)
        
        self.register_buffer('pe', pe)
    
    def forward(self, x):
        x = x + self.pe[:x.size(1), :].transpose(0, 1)
        return self.dropout(x)


class SeasonalDecomposer:
    """
    Seasonal decomposition for time series analysis
    """
    
    def __init__(self, model: str = 'additive', period: int = 7):
        self.model = model
        self.period = period
        self.trend = None
        self.seasonal = None
        self.residual = None
        self.decomposition = None
    
    def fit(self, data: pd.Series) -> 'SeasonalDecomposer':
        """Fit the seasonal decomposition model"""
        try:
            # Ensure we have enough data points
            if len(data) < 2 * self.period:
                # Extend data by repeating if too short
                repeat_times = (2 * self.period // len(data)) + 1
                data = pd.concat([data] * repeat_times)[:2 * self.period]
            
            self.decomposition = seasonal_decompose(
                data, 
                model=self.model, 
                period=self.period,
                extrapolate_trend='freq'
            )
            
            self.trend = self.decomposition.trend
            self.seasonal = self.decomposition.seasonal
            self.residual = self.decomposition.resid
            
        except Exception as e:
            # Fallback: create simple trend and seasonal components
            self.trend = data.rolling(window=self.period, center=True).mean()
            self.seasonal = data.groupby(data.index % self.period).transform('mean') - data.mean()
            self.residual = data - self.trend.fillna(data.mean()) - self.seasonal
        
        return self
    
    def transform(self, data: pd.Series) -> pd.DataFrame:
        """Transform data into components"""
        if self.decomposition is None:
            self.fit(data)
        
        return pd.DataFrame({
            'original': data,
            'trend': self.trend,
            'seasonal': self.seasonal,
            'residual': self.residual
        })
    
    def forecast_seasonal(self, steps: int) -> np.ndarray:
        """Forecast seasonal component"""
        if self.seasonal is None:
            return np.zeros(steps)
        
        # Repeat seasonal pattern
        seasonal_pattern = self.seasonal[-self.period:].values
        full_cycles = steps // self.period
        remainder = steps % self.period
        
        forecast = np.tile(seasonal_pattern, full_cycles)
        if remainder > 0:
            forecast = np.concatenate([forecast, seasonal_pattern[:remainder]])
        
        return forecast
    
    def forecast_trend(self, steps: int) -> np.ndarray:
        """Forecast trend component using linear extrapolation"""
        if self.trend is None:
            return np.zeros(steps)
        
        # Linear trend estimation from last few points
        trend_data = self.trend.dropna()
        if len(trend_data) < 2:
            return np.full(steps, trend_data.iloc[-1] if len(trend_data) > 0 else 0)
        
        # Simple linear regression for trend
        x = np.arange(len(trend_data))
        y = trend_data.values
        
        # Fit linear trend
        A = np.vstack([x, np.ones(len(x))]).T
        slope, intercept = np.linalg.lstsq(A, y, rcond=None)[0]
        
        # Forecast trend
        future_x = np.arange(len(trend_data), len(trend_data) + steps)
        trend_forecast = slope * future_x + intercept
        
        return trend_forecast


class EnsembleForecaster:
    """
    Ensemble forecasting combining multiple models
    """
    
    def __init__(self):
        self.models = {}
        self.weights = {}
        self.scaler = StandardScaler()
        self.is_fitted = False
    
    def add_model(self, name: str, model, weight: float = 1.0):
        """Add a model to the ensemble"""
        self.models[name] = model
        self.weights[name] = weight
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> 'EnsembleForecaster':
        """Fit all models in the ensemble"""
        # Scale the data
        X_scaled = self.scaler.fit_transform(X)
        
        for name, model in self.models.items():
            try:
                if hasattr(model, 'fit'):
                    # Traditional ML model
                    model.fit(X_scaled, y)
                else:
                    # Neural network model - would need custom training
                    pass
            except Exception as e:
                print(f"Failed to fit model {name}: {e}")
        
        self.is_fitted = True
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make ensemble predictions"""
        if not self.is_fitted:
            raise ValueError("Ensemble must be fitted before prediction")
        
        X_scaled = self.scaler.transform(X)
        predictions = []
        weights = []
        
        for name, model in self.models.items():
            try:
                if hasattr(model, 'predict'):
                    pred = model.predict(X_scaled)
                    predictions.append(pred)
                    weights.append(self.weights[name])
            except Exception as e:
                print(f"Failed to predict with model {name}: {e}")
        
        if not predictions:
            return np.zeros(X.shape[0])
        
        # Weighted average
        predictions = np.array(predictions)
        weights = np.array(weights)
        weights = weights / weights.sum()  # Normalize weights
        
        ensemble_pred = np.average(predictions, axis=0, weights=weights)
        return ensemble_pred


def create_sequences(data: np.ndarray, sequence_length: int, 
                    target_length: int = 1) -> Tuple[np.ndarray, np.ndarray]:
    """Create sequences for time series prediction"""
    sequences = []
    targets = []
    
    for i in range(len(data) - sequence_length - target_length + 1):
        seq = data[i:i + sequence_length]
        target = data[i + sequence_length:i + sequence_length + target_length]
        sequences.append(seq)
        targets.append(target)
    
    return np.array(sequences), np.array(targets)


def train_lstm_model(model: LSTMForecaster, train_loader: DataLoader, 
                    val_loader: DataLoader, epochs: int = 100, 
                    lr: float = 0.001) -> dict:
    """Train LSTM model with validation"""
    optimizer = optim.Adam(model.parameters(), lr=lr)
    criterion = nn.MSELoss()
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=10)
    
    train_losses = []
    val_losses = []
    
    for epoch in range(epochs):
        # Training
        model.train()
        train_loss = 0
        for batch_x, batch_y in train_loader:
            optimizer.zero_grad()
            outputs = model(batch_x)
            loss = criterion(outputs, batch_y)
            loss.backward()
            optimizer.step()
            train_loss += loss.item()
        
        # Validation
        model.eval()
        val_loss = 0
        with torch.no_grad():
            for batch_x, batch_y in val_loader:
                outputs = model(batch_x)
                loss = criterion(outputs, batch_y)
                val_loss += loss.item()
        
        avg_train_loss = train_loss / len(train_loader)
        avg_val_loss = val_loss / len(val_loader)
        
        train_losses.append(avg_train_loss)
        val_losses.append(avg_val_loss)
        
        scheduler.step(avg_val_loss)
        
        if epoch % 10 == 0:
            print(f'Epoch {epoch}, Train Loss: {avg_train_loss:.4f}, Val Loss: {avg_val_loss:.4f}')
        
        # Early stopping
        if len(val_losses) > 20 and val_losses[-1] > val_losses[-10]:
            print(f'Early stopping at epoch {epoch}')
            break
    
    return {'train_losses': train_losses, 'val_losses': val_losses}


def prepare_forecasting_data(df: pd.DataFrame, target_column: str, 
                           feature_columns: List[str], 
                           sequence_length: int = 30) -> Tuple:
    """Prepare data for forecasting models"""
    # Sort by date
    df_sorted = df.sort_values('Date').copy()
    
    # Create features matrix
    features = df_sorted[feature_columns].values
    targets = df_sorted[target_column].values
    
    # Normalize features
    scaler_X = StandardScaler()
    scaler_y = StandardScaler()
    
    features_scaled = scaler_X.fit_transform(features)
    targets_scaled = scaler_y.fit_transform(targets.reshape(-1, 1)).flatten()
    
    # Create sequences
    X_seq, y_seq = create_sequences(features_scaled, sequence_length)
    
    # Split into train/val/test
    train_size = int(0.7 * len(X_seq))
    val_size = int(0.2 * len(X_seq))
    
    X_train = X_seq[:train_size]
    y_train = y_seq[:train_size]
    X_val = X_seq[train_size:train_size + val_size]
    y_val = y_seq[train_size:train_size + val_size]
    X_test = X_seq[train_size + val_size:]
    y_test = y_seq[train_size + val_size:]
    
    return (X_train, y_train, X_val, y_val, X_test, y_test, scaler_X, scaler_y)