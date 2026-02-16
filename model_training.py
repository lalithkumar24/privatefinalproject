"""
model_training.py
=================
MLOps-ready training pipeline for Rank-Based Ensemble.
Only trains the essential models needed for the ensemble.
Author: Lalith Kumar
Last Edit: 23/01/2026
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import RGCNConv, BatchNorm
import xgboost as xgb
import time
import pickle
import hashlib
import os
import copy
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import yaml
import json

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, 
                             f1_score, roc_auc_score, roc_curve,
                             precision_recall_curve, auc, confusion_matrix)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    from sklearnex import patch_sklearn
    patch_sklearn()
    logger.info("Intel scikit-learn-intelex activated for 10-100x speedup")
except ImportError:
    logger.warning("scikit-learn-intelex not available, using standard sklearn")


class ModelConfig:
    """Configuration for model training"""
    def __init__(self, config_path: Optional[str] = None):
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
        else:
            config = {}
        
        # Random Forest config
        self.rf_n_estimators = config.get('rf_n_estimators', 200)
        self.rf_max_depth = config.get('rf_max_depth', 15)
        
        # XGBoost config
        self.xgb_num_rounds = config.get('xgb_num_rounds', 500)
        self.xgb_early_stopping = config.get('xgb_early_stopping', 50)
        self.xgb_use_gpu = config.get('xgb_use_gpu', True)
        
        # R-GCN config
        self.rgcn_hidden = config.get('rgcn_hidden', 64)
        self.rgcn_epochs = config.get('rgcn_epochs', 200)
        self.rgcn_lr = config.get('rgcn_lr', 0.005)
        self.rgcn_patience = config.get('rgcn_patience', 30)
        self.rgcn_force_cpu = config.get('rgcn_force_cpu', False)
        
        # General
        self.random_seed = config.get('random_seed', 42)
        self.cache_dir = config.get('cache_dir', './model_cache')
        self.use_cache = config.get('use_cache', True)
        
    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}


class DeFiRGCN(torch.nn.Module):
    """Relational Graph Convolutional Network for DeFi risk prediction"""
    
    def __init__(self, in_channels: int, hidden_channels: int, num_relations: int):
        super().__init__()
        self.conv1 = RGCNConv(in_channels, hidden_channels, num_relations)
        self.bn1 = BatchNorm(hidden_channels)
        self.conv2 = RGCNConv(hidden_channels, hidden_channels // 2, num_relations)
        self.bn2 = BatchNorm(hidden_channels // 2)
        self.fc = nn.Linear(hidden_channels // 2, 1)
    
    def forward(self, x, edge_index, edge_type):
        x = F.leaky_relu(self.bn1(self.conv1(x, edge_index, edge_type)))
        x = F.dropout(x, p=0.3, training=self.training)
        x = F.leaky_relu(self.bn2(self.conv2(x, edge_index, edge_type)))
        return self.fc(x)


class ModelTrainer:
    """MLOps-ready model training with versioning and tracking"""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.models = {}
        self.metrics = {}
        self.training_history = []
        
    def _get_cache_key(self, X_train_shape: tuple, model_name: str) -> str:
        """Generate cache key for model"""
        key_str = f"{X_train_shape}_{model_name}_{self.config.random_seed}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _load_cached_model(self, model_name: str, cache_key: str) -> Optional[Dict]:
        """Load cached model and results"""
        cache_path = os.path.join(self.config.cache_dir, f'{model_name}_{cache_key}.pkl')
        if os.path.exists(cache_path):
            logger.info(f"Loading cached {model_name}")
            with open(cache_path, 'rb') as f:
                return pickle.load(f)
        return None
    
    def _save_cached_model(self, model, model_name: str, results: Dict, cache_key: str):
        """Save model and results to cache"""
        os.makedirs(self.config.cache_dir, exist_ok=True)
        cache_path = os.path.join(self.config.cache_dir, f'{model_name}_{cache_key}.pkl')
        with open(cache_path, 'wb') as f:
            pickle.dump({'model': model, 'results': results, 'model_name': model_name}, f)
        logger.info(f"Cached {model_name} to {cache_path}")
    
    def _save_model_immediately(self, model_name: str, model, results: Dict):
        """Save model immediately after training (emergency backup)"""
        try:
            backup_dir = os.path.join(self.config.cache_dir, 'emergency_models')
            os.makedirs(backup_dir, exist_ok=True)
            
            model_path = os.path.join(backup_dir, f'{model_name.lower()}_backup.pkl')
            with open(model_path, 'wb') as f:
                pickle.dump(model, f)
            
            logger.info(f"✓ {model_name} backed up immediately to {model_path}")
        except Exception as e:
            logger.warning(f"Could not backup {model_name}: {str(e)}")
    
    def _evaluate(self, y_true, y_pred, y_proba, model_name: str, split: str = "test") -> Dict:
        """Compute comprehensive metrics"""
        try:
            roc_auc = roc_auc_score(y_true, y_proba)
        except:
            roc_auc = 0.5
        
        prec, rec, _ = precision_recall_curve(y_true, y_proba)
        pr_auc = auc(rec, prec)
        
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        
        return {
            'model': model_name,
            'split': split,
            'accuracy': accuracy_score(y_true, y_pred),
            'precision': precision_score(y_true, y_pred, zero_division=0),
            'recall': recall_score(y_true, y_pred, zero_division=0),
            'f1': f1_score(y_true, y_pred, zero_division=0),
            'roc_auc': roc_auc,
            'pr_auc': pr_auc,
            'tn': int(tn),
            'fp': int(fp),
            'fn': int(fn),
            'tp': int(tp),
            'specificity': tn / (tn + fp) if (tn + fp) > 0 else 0
        }
    
    def train_random_forest(self, X_train, X_test, y_train, y_test) -> Dict:
        """Train Random Forest classifier"""
        cache_key = self._get_cache_key(X_train.shape, 'RandomForest')
        
        if self.config.use_cache:
            cached = self._load_cached_model('RandomForest', cache_key)
            if cached:
                self.models['RandomForest'] = cached['model']
                return cached['results']
        
        logger.info("Training Random Forest...")
        start_time = time.time()
        
        model = RandomForestClassifier(
            n_estimators=self.config.rf_n_estimators,
            max_depth=self.config.rf_max_depth,
            class_weight='balanced',
            random_state=self.config.random_seed,
            n_jobs=-1
        )
        
        model.fit(X_train, y_train)
        train_time = time.time() - start_time
        
        # Evaluate
        train_metrics = self._evaluate(
            y_train, model.predict(X_train), 
            model.predict_proba(X_train)[:, 1], 
            'RandomForest', 'train'
        )
        test_metrics = self._evaluate(
            y_test, model.predict(X_test), 
            model.predict_proba(X_test)[:, 1], 
            'RandomForest', 'test'
        )
        
        results = {
            'train_metrics': train_metrics,
            'test_metrics': test_metrics,
            'train_time': train_time,
            'feature_importances': model.feature_importances_.tolist()
        }
        
        self.models['RandomForest'] = model
        self.metrics['RandomForest'] = results
        
        # Save immediately after training
        self._save_model_immediately('RandomForest', model, results)
        
        if self.config.use_cache:
            self._save_cached_model(model, 'RandomForest', results, cache_key)
        
        logger.info(f"Random Forest trained in {train_time:.2f}s - ROC-AUC: {test_metrics['roc_auc']:.4f}")
        return results
    
    def train_xgboost(self, X_train, X_test, y_train, y_test) -> Dict:
        """Train XGBoost classifier"""
        cache_key = self._get_cache_key(X_train.shape, 'XGBoost')
        
        if self.config.use_cache:
            cached = self._load_cached_model('XGBoost', cache_key)
            if cached:
                self.models['XGBoost'] = cached['model']
                return cached['results']
        
        logger.info("Training XGBoost...")
        start_time = time.time()
        
        scale_pos_weight = (len(y_train) - y_train.sum()) / y_train.sum()
        dtrain = xgb.DMatrix(X_train, label=y_train)
        dtest = xgb.DMatrix(X_test, label=y_test)
        
        params = {
            'objective': 'binary:logistic',
            'eval_metric': 'auc',
            'scale_pos_weight': scale_pos_weight,
            'random_state': self.config.random_seed,
            'tree_method': 'hist'
        }
        
        if self.config.xgb_use_gpu and torch.cuda.is_available():
            params['device'] = 'cuda'
            logger.info("Using GPU for XGBoost")
        
        evals = [(dtest, 'test')]
        model = xgb.train(
            params, dtrain,
            num_boost_round=self.config.xgb_num_rounds,
            evals=evals,
            early_stopping_rounds=self.config.xgb_early_stopping,
            verbose_eval=False
        )
        
        train_time = time.time() - start_time
        
        # Evaluate
        train_proba = model.predict(dtrain)
        test_proba = model.predict(dtest)
        
        train_metrics = self._evaluate(
            y_train, (train_proba > 0.5).astype(int), 
            train_proba, 'XGBoost', 'train'
        )
        test_metrics = self._evaluate(
            y_test, (test_proba > 0.5).astype(int), 
            test_proba, 'XGBoost', 'test'
        )
        
        results = {
            'train_metrics': train_metrics,
            'test_metrics': test_metrics,
            'train_time': train_time,
            'best_iteration': model.best_iteration,
            'feature_importances': model.get_score(importance_type='weight')
        }
        
        self.models['XGBoost'] = model
        self.metrics['XGBoost'] = results
        
        # Save immediately after training
        self._save_model_immediately('XGBoost', model, results)
        
        if self.config.use_cache:
            self._save_cached_model(model, 'XGBoost', results, cache_key)
        
        logger.info(f"XGBoost trained in {train_time:.2f}s - ROC-AUC: {test_metrics['roc_auc']:.4f}")
        return results
    
    def train_rgcn(self, graph_data, X_train_shape: tuple) -> Dict:
        """Train R-GCN model with automatic CPU fallback for low memory GPUs"""
        cache_key = self._get_cache_key(X_train_shape, 'RGCN')
        
        if self.config.use_cache:
            cached = self._load_cached_model('RGCN', cache_key)
            if cached:
                self.models['RGCN'] = cached['model']
                return cached['results']
        
        logger.info("Training R-GCN...")
        start_time = time.time()
        
        # Smart device selection with memory check
        if self.config.rgcn_force_cpu:
            device = torch.device('cpu')
            logger.info("⚙️  R-GCN: Using CPU (forced by config)")
        elif torch.cuda.is_available():
            # Check if GPU has enough memory
            gpu_memory_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
            if gpu_memory_gb < 4.0:  # Less than 4GB GPU = use CPU
                device = torch.device('cpu')
                logger.warning(f"⚠️  GPU memory ({gpu_memory_gb:.2f} GB) too small for R-GCN")
                logger.warning(f"   Automatically switching to CPU to avoid OOM errors")
            else:
                device = torch.device('cuda')
                logger.info(f"✓ R-GCN: Using GPU ({gpu_memory_gb:.2f} GB available)")
        else:
            device = torch.device('cpu')
            logger.info("⚙️  R-GCN: Using CPU (no GPU available)")
        
        # Clear GPU memory before starting
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            import gc
            gc.collect()
        
        num_relations = len(torch.unique(graph_data.edge_type))
        
        model = DeFiRGCN(
            X_train_shape[1], 
            self.config.rgcn_hidden, 
            num_relations
        ).to(device)
        
        data = graph_data.to(device)
        
        pos_weight = torch.tensor([
            (len(data.y[data.train_mask]) - data.y[data.train_mask].sum()) / 
            data.y[data.train_mask].sum()
        ]).to(device)
        
        criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
        optimizer = torch.optim.Adam(
            model.parameters(), 
            lr=self.config.rgcn_lr, 
            weight_decay=1e-4
        )
        
        best_acc, best_model, patience_counter = 0, None, 0
        
        for epoch in range(self.config.rgcn_epochs):
            # Train
            model.train()
            optimizer.zero_grad()
            out = model(data.x, data.edge_index, data.edge_type).squeeze()
            loss = criterion(out[data.train_mask], data.y[data.train_mask].float())
            loss.backward()
            optimizer.step()
            
            # Validate
            model.eval()
            with torch.no_grad():
                val_out = model(data.x, data.edge_index, data.edge_type).squeeze()
                val_acc = ((val_out[data.test_mask] > 0).float() == 
                          data.y[data.test_mask]).float().mean()
                
                if val_acc > best_acc:
                    best_acc = val_acc
                    best_model = copy.deepcopy(model.state_dict())
                    patience_counter = 0
                else:
                    patience_counter += 1
                    
                if patience_counter >= self.config.rgcn_patience:
                    logger.info(f"Early stopping at epoch {epoch}")
                    break
            
            # Log progress every 20 epochs
            if (epoch + 1) % 20 == 0:
                logger.info(f"  Epoch {epoch+1}/{self.config.rgcn_epochs} - Loss: {loss.item():.4f}, Val Acc: {val_acc:.4f}")
        
        model.load_state_dict(best_model)
        train_time = time.time() - start_time
        
        # Move model to CPU for evaluation (to free GPU memory)
        model = model.cpu()
        data = graph_data.cpu()
        
        # Clear GPU cache
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        # Evaluate
        model.eval()
        with torch.no_grad():
            out = torch.sigmoid(
                model(data.x, data.edge_index, data.edge_type).squeeze()
            ).cpu().numpy()
        
        train_proba = out[data.train_mask.cpu().numpy()]
        test_proba = out[data.test_mask.cpu().numpy()]
        
        train_metrics = self._evaluate(
            data.y[data.train_mask].cpu().numpy(),
            (train_proba > 0.5).astype(int),
            train_proba,
            'RGCN', 'train'
        )
        test_metrics = self._evaluate(
            data.y[data.test_mask].cpu().numpy(),
            (test_proba > 0.5).astype(int),
            test_proba,
            'RGCN', 'test'
        )
        
        results = {
            'train_metrics': train_metrics,
            'test_metrics': test_metrics,
            'train_time': train_time,
            'device_used': str(device)
        }
        
        self.models['RGCN'] = model
        self.metrics['RGCN'] = results
        
        # Save immediately after training
        self._save_model_immediately('RGCN', model, results)
        
        if self.config.use_cache:
            self._save_cached_model(model, 'RGCN', results, cache_key)
        
        logger.info(f"R-GCN trained in {train_time:.2f}s on {device} - ROC-AUC: {test_metrics['roc_auc']:.4f}")
        return results
    
    def train_all(self, X_train, X_test, y_train, y_test, graph_data=None):
        """Train all models needed for the ensemble"""
        logger.info("=" * 80)
        logger.info("TRAINING ALL MODELS FOR RANK-BASED ENSEMBLE")
        logger.info("=" * 80)
        
        # Train Random Forest
        self.train_random_forest(X_train, X_test, y_train, y_test)
        
        # Train XGBoost
        self.train_xgboost(X_train, X_test, y_train, y_test)
        
        # Train R-GCN if graph data available
        if graph_data is not None:
            self.train_rgcn(graph_data, X_train.shape)
        
        logger.info("All models trained successfully!")
        logger.info("=" * 80)
        
        return self.models, self.metrics
    
    def save_models(self, output_dir: str = 'models'):
        """Save all models for production deployment"""
        os.makedirs(output_dir, exist_ok=True)
        
        for name, model in self.models.items():
            model_path = os.path.join(output_dir, f'{name.lower()}.pkl')
            with open(model_path, 'wb') as f:
                pickle.dump(model, f)
            logger.info(f"Saved {name} to {model_path}")
        
        # Save metrics
        metrics_path = os.path.join(output_dir, 'metrics.json')
        with open(metrics_path, 'w') as f:
            # Convert numpy types to native Python types for JSON serialization
            serializable_metrics = {}
            for k, v in self.metrics.items():
                serializable_metrics[k] = json.loads(
                    json.dumps(v, default=lambda x: float(x) if isinstance(x, np.floating) else x)
                )
            json.dump(serializable_metrics, f, indent=2)
        logger.info(f"Saved metrics to {metrics_path}")


class RankBasedEnsemble:
    """Rank-based ensemble combining multiple models"""
    
    def __init__(self, models_dict: Dict):
        self.models = models_dict
        self.base_model_names = ['RandomForest', 'XGBoost']
        if 'RGCN' in models_dict:
            self.base_model_names.append('RGCN')
        
        logger.info(f"Rank-Based Ensemble initialized with: {self.base_model_names}")
    
    def _get_predictions(self, model_name: str, X_test, graph_data=None) -> np.ndarray:
        """Get probability predictions from a model"""
        model = self.models[model_name]
        
        if model_name == 'XGBoost':
            return model.predict(xgb.DMatrix(X_test))
        
        elif model_name == 'RandomForest':
            return model.predict_proba(X_test)[:, 1]
        
        elif model_name == 'RGCN':
            if graph_data is None:
                raise ValueError("graph_data required for RGCN predictions")
            model.eval()
            with torch.no_grad():
                out = torch.sigmoid(
                    model(graph_data.x, graph_data.edge_index, 
                         graph_data.edge_type).squeeze()
                ).cpu().numpy()
                return out[graph_data.test_mask.cpu().numpy()]
        
        else:
            raise ValueError(f"Unknown model: {model_name}")
    
    def predict_proba(self, X_test, graph_data=None) -> np.ndarray:
        """
        Generate rank-based ensemble predictions
        
        Args:
            X_test: Test features
            graph_data: Graph data (required if RGCN is in ensemble)
            
        Returns:
            Ensemble probability predictions
        """
        probs_list = []
        
        for model_name in self.base_model_names:
            try:
                probs = self._get_predictions(model_name, X_test, graph_data)
                probs_list.append(probs)
                logger.debug(f"Got predictions from {model_name}")
            except Exception as e:
                logger.warning(f"Skipping {model_name}: {str(e)}")
        
        if len(probs_list) == 0:
            raise ValueError("No valid models for ensemble")
        
        # Rank-based averaging
        ranks = [pd.Series(p).rank(pct=True).values for p in probs_list]
        ensemble_proba = np.mean(ranks, axis=0)
        
        logger.info(f"Ensemble predictions computed from {len(probs_list)} models")
        return ensemble_proba
    
    def predict(self, X_test, graph_data=None, threshold: float = 0.5) -> np.ndarray:
        """Generate binary predictions"""
        proba = self.predict_proba(X_test, graph_data)
        return (proba > threshold).astype(int)
    
    def evaluate(self, X_test, y_test, graph_data=None) -> Dict:
        """Evaluate ensemble performance"""
        proba = self.predict_proba(X_test, graph_data)
        pred = (proba > 0.5).astype(int)
        
        try:
            roc_auc = roc_auc_score(y_test, proba)
        except:
            roc_auc = 0.5
        
        prec, rec, _ = precision_recall_curve(y_test, proba)
        pr_auc = auc(rec, prec)
        
        tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
        
        results = {
            'model': 'RankBasedEnsemble',
            'accuracy': accuracy_score(y_test, pred),
            'precision': precision_score(y_test, pred, zero_division=0),
            'recall': recall_score(y_test, pred, zero_division=0),
            'f1': f1_score(y_test, pred, zero_division=0),
            'roc_auc': roc_auc,
            'pr_auc': pr_auc,
            'tn': int(tn),
            'fp': int(fp),
            'fn': int(fn),
            'tp': int(tp),
            'specificity': tn / (tn + fp) if (tn + fp) > 0 else 0
        }
        
        logger.info(f"Ensemble ROC-AUC: {roc_auc:.4f}, F1: {results['f1']:.4f}")
        return results
    
    def save(self, output_path: str):
        """Save ensemble configuration"""
        config = {
            'base_models': self.base_model_names,
            'ensemble_type': 'rank_based',
            'created_at': datetime.now().isoformat()
        }
        
        with open(output_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
        
        logger.info(f"Ensemble config saved to {output_path}")


def load_models_from_disk(models_dir: str = 'models') -> Dict:
    """Load all saved models from disk"""
    models_dict = {}
    
    model_files = {
        'RandomForest': 'randomforest.pkl',
        'XGBoost': 'xgboost.pkl',
        'RGCN': 'rgcn.pkl'
    }
    
    for name, filename in model_files.items():
        path = os.path.join(models_dir, filename)
        if os.path.exists(path):
            with open(path, 'rb') as f:
                models_dict[name] = pickle.load(f)
            logger.info(f"Loaded {name} from {path}")
    
    if len(models_dict) == 0:
        raise FileNotFoundError(f"No models found in {models_dir}")
    
    return models_dict
