"""
inference.py
============
Production inference pipeline for Rank-Based Ensemble.
Optimized for real-time prediction with proper error handling.
Author: Lalith Kumar
Last Edit: 23/01/2026
"""

import numpy as np
import pandas as pd
import torch
import pickle
import logging
import yaml
import os
from typing import Dict, Union, Optional, List
from datetime import datetime
import xgboost as xgb

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class InferenceConfig:
    """Configuration for inference pipeline"""
    def __init__(self, config_path: Optional[str] = None):
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
        else:
            config = {}
        
        self.models_dir = config.get('models_dir', 'models')
        self.artifacts_dir = config.get('artifacts_dir', 'artifacts')
        self.default_threshold = config.get('default_threshold', 0.5)
        self.batch_size = config.get('batch_size', 1000)


class FeatureEngineering:
    """Feature engineering for inference - same as training"""
    
    @staticmethod
    def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
        """Apply same feature engineering as training"""
        df = df.copy().fillna(0)
        
        # Behavioral Features
        df['tx_velocity'] = df['incoming_tx_count'] + df['outgoing_tx_count']
        df['tx_velocity_per_day'] = df['tx_velocity'] / (df['wallet_age'] / 86400 + 1)
        df['tx_imbalance_ratio'] = (df['incoming_tx_count'] - df['outgoing_tx_count']) / (df['tx_velocity'] + 1)
        df['tx_activity_score'] = df['tx_velocity'] * np.log1p(df['wallet_age'])
        df['gas_efficiency'] = df['total_gas_paid_eth'] / (df['tx_velocity'] + 1)
        df['risky_tx_ratio'] = df['risky_tx_count'] / (df['tx_velocity'] + 1)
        
        # Financial Health
        df['net_flow_eth'] = df['incoming_tx_sum_eth'] - df['outgoing_tx_sum_eth']
        df['balance_to_max_ratio'] = df['total_balance_eth'] / (df['max_eth_ever'] + 1e-9)
        df['balance_volatility'] = (df['max_eth_ever'] - df['min_eth_ever']) / (df['max_eth_ever'] + 1e-9)
        df['liquidity_score'] = df['total_balance_eth'] / (df['outgoing_tx_avg_eth'] + 1)
        
        # Lending Protocol Features
        df['collateral_utilization'] = df['total_available_borrows_eth'] / (df['total_collateral_eth'] + 1)
        df['repay_rate'] = (df['repay_amount_sum_eth'] / (df['borrow_amount_sum_eth'] + 1e-9)).clip(0, 1)
        df['borrow_to_collateral'] = df['borrow_amount_sum_eth'] / (df['total_collateral_eth'] + 1)
        df['has_been_liquidated'] = (df['liquidation_count'] > 0).astype(int)
        
        # Risk & Stress Metrics
        df['current_to_avg_risk'] = df['risk_factor'] / (df['avg_risk_factor'] + 0.001)
        df['financial_stress_score'] = (
            df['borrow_to_collateral'] * 0.3 + 
            df['risk_factor'] * 0.3 + 
            (df['liquidation_count'] > 0).astype(float) * 0.2 + 
            (1 - df['repay_rate']) * 0.2
        )
        
        # Market Interaction
        df['risk_during_high_volatility'] = df['risk_factor'] * df['market_natr']
        df['borrow_in_downtrend'] = ((df['market_ht_trendmode'] == 0) & (df['borrow_count'] > 0)).astype(int)
        
        # Temporal Features
        df['tx_recency_score'] = np.exp(-((df['borrow_timestamp'] - df['last_tx_timestamp']) / 86400) / 30)
        
        # Interaction & Anomaly Features
        df['risky_behavior_x_poor_repay'] = df['risky_tx_ratio'] * (1 - df['repay_rate'])
        df['is_borrow_outlier'] = (df['borrow_amount_sum_eth'] > df['borrow_amount_sum_eth'].quantile(0.95)).astype(int)

        return df.replace([np.inf, -np.inf], 0).fillna(0)


class InferencePipeline:
    """Production-ready inference pipeline"""
    
    def __init__(self, config: InferenceConfig):
        self.config = config
        self.models = {}
        self.scaler = None
        self.feature_names = None
        self.metadata = None
        self._loaded = False
        
    def load_artifacts(self):
        """Load all required artifacts for inference"""
        logger.info("Loading inference artifacts...")
        
        # Load scaler
        scaler_path = os.path.join(self.config.artifacts_dir, 'scaler.pkl')
        with open(scaler_path, 'rb') as f:
            self.scaler = pickle.load(f)
        logger.info(f"Loaded scaler from {scaler_path}")
        
        # Load feature names
        features_path = os.path.join(self.config.artifacts_dir, 'feature_names.pkl')
        with open(features_path, 'rb') as f:
            self.feature_names = pickle.load(f)
        logger.info(f"Loaded {len(self.feature_names)} feature names")
        
        # Load metadata
        metadata_path = os.path.join(self.config.artifacts_dir, 'metadata.yaml')
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r') as f:
                self.metadata = yaml.unsafe_load(f)
            logger.info(f"Loaded metadata")
        
        # Load models
        model_files = {
            'RandomForest': 'randomforest.pkl',
            'XGBoost': 'xgboost.pkl',
            'RGCN': 'rgcn.pkl'
        }
        
        for name, filename in model_files.items():
            path = os.path.join(self.config.models_dir, filename)
            if os.path.exists(path):
                with open(path, 'rb') as f:
                    self.models[name] = pickle.load(f)
                logger.info(f"Loaded {name}")
        
        if len(self.models) < 2:
            raise ValueError("Need at least 2 models for ensemble")
        
        self._loaded = True
        logger.info(f"Successfully loaded {len(self.models)} models")
    
    def _validate_input(self, df: pd.DataFrame):
        """Validate input data"""
        if df.empty:
            raise ValueError("Input dataframe is empty")
        
        # Check for required columns (basic check)
        required_base_cols = ['incoming_tx_count', 'outgoing_tx_count', 'wallet_age']
        missing = [c for c in required_base_cols if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
    
    def _preprocess(self, df: pd.DataFrame) -> np.ndarray:
        """Preprocess input data"""
        # Apply feature engineering
        df_engineered = FeatureEngineering.engineer_features(df)
        
        # Select features in correct order (handle missing cols with 0)
        X = df_engineered.reindex(columns=self.feature_names, fill_value=0)
        
        # Apply scaling
        X_scaled = self.scaler.transform(X)
        
        return X_scaled
    
    def _get_model_predictions(self, model_name: str, X: np.ndarray) -> np.ndarray:
        """Get predictions from a single model"""
        model = self.models[model_name]
        
        if model_name == 'XGBoost':
            return model.predict(xgb.DMatrix(X))
        elif model_name == 'RandomForest':
            return model.predict_proba(X)[:, 1]
        else:
            raise ValueError(f"Model {model_name} not supported in inference")
    
    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        """
        Generate probability predictions using rank-based ensemble
        
        Args:
            df: Raw input dataframe with wallet features
            
        Returns:
            Array of probability predictions
        """
        if not self._loaded:
            raise RuntimeError("Models not loaded. Call load_artifacts() first")
        
        # Validate and preprocess
        self._validate_input(df)
        X_scaled = self._preprocess(df)
        
        # Get predictions from each model
        probs_list = []
        available_models = ['RandomForest', 'XGBoost']
        
        for model_name in available_models:
            if model_name in self.models:
                try:
                    probs = self._get_model_predictions(model_name, X_scaled)
                    probs_list.append(probs)
                except Exception as e:
                    logger.warning(f"Skipping {model_name}: {str(e)}")
        
        if len(probs_list) == 0:
            raise RuntimeError("No valid models for prediction")
        
        # Use simple mean for ensemble instead of rank
        # Rank-based only works for large batches, single-sample rank is always 1.0
        ensemble_proba = np.mean(probs_list, axis=0)
        
        return ensemble_proba
    
    def predict(self, df: pd.DataFrame, threshold: Optional[float] = None) -> np.ndarray:
        """
        Generate binary predictions
        
        Args:
            df: Raw input dataframe
            threshold: Classification threshold (default from config)
            
        Returns:
            Array of binary predictions (0 or 1)
        """
        if threshold is None:
            threshold = self.config.default_threshold
        
        proba = self.predict_proba(df)
        return (proba >= threshold).astype(int)
    
    def predict_with_confidence(self, df: pd.DataFrame, threshold: Optional[float] = None) -> pd.DataFrame:
        """
        Generate predictions with confidence scores and risk levels
        
        Args:
            df: Raw input dataframe
            threshold: Classification threshold
            
        Returns:
            DataFrame with predictions, probabilities, and risk levels
        """
        if threshold is None:
            threshold = self.config.default_threshold
        
        proba = self.predict_proba(df)
        pred = (proba >= threshold).astype(int)
        
        # Assign risk levels
        risk_level = pd.cut(
            proba, 
            bins=[0, 0.3, 0.6, 0.8, 1.0],
            labels=['Low', 'Medium', 'High', 'Critical']
        )
        
        results = pd.DataFrame({
            'prediction': pred,
            'probability': proba,
            'risk_level': risk_level,
            'confidence': np.where(pred == 1, proba, 1 - proba)
        })

        # Calculate Credit Score
        # Formula: 850 - (0.7 * p_rank + 0.3 * stress) * 550
        # Re-calculate features to get stress score (optimized access)
        # Note: In a high-perf scenario we would avoid double-engineering, 
        # but for now this ensures we have the exact stress value used.
        df_eng = FeatureEngineering.engineer_features(df)
        stress = df_eng['financial_stress_score'].values
        
        # Clip stress to [0,1] just in case, though formula implies it's 0-1
        stress = np.clip(stress, 0, 1)
        
        # Calculate score
        credit_score = 850 - (0.7 * proba + 0.3 * stress) * 550
        results['credit_score'] = credit_score.astype(int)
        
        return results
    
    def batch_predict(self, df: pd.DataFrame, threshold: Optional[float] = None) -> pd.DataFrame:
        """
        Predict on large datasets in batches
        
        Args:
            df: Raw input dataframe (can be large)
            threshold: Classification threshold
            
        Returns:
            DataFrame with predictions
        """
        if len(df) <= self.config.batch_size:
            return self.predict_with_confidence(df, threshold)
        
        logger.info(f"Processing {len(df)} samples in batches of {self.config.batch_size}")
        
        results_list = []
        for i in range(0, len(df), self.config.batch_size):
            batch = df.iloc[i:i + self.config.batch_size]
            batch_results = self.predict_with_confidence(batch, threshold)
            results_list.append(batch_results)
            
            if (i // self.config.batch_size + 1) % 10 == 0:
                logger.info(f"Processed {i + len(batch)}/{len(df)} samples")
        
        return pd.concat(results_list, ignore_index=True)


class ModelMonitor:
    """Monitor model predictions for drift and quality"""
    
    def __init__(self, predictions_dir: str = 'predictions'):
        self.predictions_dir = predictions_dir
        os.makedirs(predictions_dir, exist_ok=True)
    
    def log_predictions(self, df_input: pd.DataFrame, predictions: pd.DataFrame, 
                       batch_id: Optional[str] = None):
        """Log predictions for monitoring"""
        if batch_id is None:
            batch_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Combine input and predictions
        log_df = pd.concat([df_input.reset_index(drop=True), predictions], axis=1)
        
        # Save to file
        log_path = os.path.join(self.predictions_dir, f'predictions_{batch_id}.csv')
        log_df.to_csv(log_path, index=False)
        logger.info(f"Logged {len(log_df)} predictions to {log_path}")
        
        # Compute statistics
        stats = {
            'batch_id': batch_id,
            'timestamp': datetime.now().isoformat(),
            'num_samples': len(predictions),
            'positive_rate': predictions['prediction'].mean(),
            'avg_probability': predictions['probability'].mean(),
            'risk_level_distribution': predictions['risk_level'].value_counts().to_dict()
        }
        
        stats_path = os.path.join(self.predictions_dir, f'stats_{batch_id}.yaml')
        with open(stats_path, 'w') as f:
            yaml.dump(stats, f, default_flow_style=False)
        
        return stats


# Example usage functions
def create_inference_pipeline(config_path: Optional[str] = None) -> InferencePipeline:
    """Factory function to create and load inference pipeline"""
    config = InferenceConfig(config_path)
    pipeline = InferencePipeline(config)
    pipeline.load_artifacts()
    return pipeline


def predict_single_wallet(pipeline: InferencePipeline, wallet_data: Dict) -> Dict:
    """
    Predict risk for a single wallet
    
    Args:
        pipeline: Loaded inference pipeline
        wallet_data: Dictionary with wallet features
        
    Returns:
        Dictionary with prediction results
    """
    df = pd.DataFrame([wallet_data])
    results = pipeline.predict_with_confidence(df)
    
    return {
        'prediction': int(results['prediction'].iloc[0]),
        'probability': float(results['probability'].iloc[0]),
        'risk_level': str(results['risk_level'].iloc[0]),
        'confidence': float(results['confidence'].iloc[0]),
        'credit_score': int(results['credit_score'].iloc[0])
    }


if __name__ == '__main__':
    # Example usage
    logger.info("Initializing inference pipeline...")
    
    # Create pipeline
    pipeline = create_inference_pipeline()
    
    # Example: Single prediction
    example_wallet = {
        'incoming_tx_count': 100,
        'outgoing_tx_count': 80,
        'wallet_age': 86400 * 365,  # 1 year in seconds
        'total_balance_eth': 10.5,
        # ... add all required features
    }
    
    result = predict_single_wallet(pipeline, example_wallet)
    logger.info(f"Prediction result: {result}")