"""
main.py
=======
Complete MLOps workflow for DeFi Credit Risk Prediction using Rank-Based Ensemble
Author: Lalith Kumar
Last Edit: 23/01/2026
"""

import argparse
import logging
import pandas as pd
import os
from datetime import datetime

from data_preparation import DataPreparationPipeline, DataConfig
from model_training import ModelTrainer, ModelConfig, RankBasedEnsemble
from inference import InferencePipeline, InferenceConfig, ModelMonitor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'mlops_run_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def train_pipeline(data_path: str, config_path: str = None, output_dir: str = 'outputs', subset_size: int = None):
    """
    Complete training pipeline
    
    Args:
        data_path: Path to raw data CSV
        config_path: Path to config YAML (optional)
        output_dir: Directory for outputs
    """
    logger.info("="*80)
    logger.info("STARTING TRAINING PIPELINE")
    logger.info("="*80)
    
    # Create output directories
    models_dir = os.path.join(output_dir, 'models')
    artifacts_dir = os.path.join(output_dir, 'artifacts')
    results_dir = os.path.join(output_dir, 'results')
    
    for d in [models_dir, artifacts_dir, results_dir]:
        os.makedirs(d, exist_ok=True)
    
    # Load data
    logger.info(f"Loading data from {data_path}")
    df_raw = pd.read_parquet(data_path)
    logger.info(f"Loaded {len(df_raw)} samples with {len(df_raw.columns)} columns")
    
    # Data preparation
    logger.info("\n--- PHASE 1: DATA PREPARATION ---")
    data_config = DataConfig(config_path)
    if subset_size:
        data_config.subset_size = subset_size
        logger.info(f"Using subset size: {subset_size}")
    data_pipeline = DataPreparationPipeline(data_config)
    
    prepared_data = data_pipeline.prepare(df_raw, target_col='target')
    
    # Save data artifacts
    data_pipeline.save_artifacts(artifacts_dir)
    
    # Model training
    logger.info("\n--- PHASE 2: MODEL TRAINING ---")
    model_config = ModelConfig(config_path)
    trainer = ModelTrainer(model_config)
    
    models_dict, metrics = trainer.train_all(
        prepared_data['X_train'],
        prepared_data['X_test'],
        prepared_data['y_train'],
        prepared_data['y_test'],
        prepared_data['graph_data']
    )
    
    # Save models
    trainer.save_models(models_dir)
    
    # Ensemble evaluation
    logger.info("\n--- PHASE 3: ENSEMBLE EVALUATION ---")
    ensemble = RankBasedEnsemble(models_dict)
    
    ensemble_results = ensemble.evaluate(
        prepared_data['X_test'],
        prepared_data['y_test'],
        prepared_data['graph_data']
    )
    
    # Save ensemble config
    ensemble_config_path = os.path.join(models_dir, 'ensemble_config.yaml')
    ensemble.save(ensemble_config_path)
    
    # Save results summary
    results_summary = {
        'timestamp': datetime.now().isoformat(),
        'data_info': {
            'total_samples': len(df_raw),
            'train_samples': len(prepared_data['X_train']),
            'test_samples': len(prepared_data['X_test']),
            'num_features': len(prepared_data['feature_names'])
        },
        'individual_models': metrics,
        'ensemble': ensemble_results
    }
    
    import yaml
    results_path = os.path.join(results_dir, 'training_results.yaml')
    with open(results_path, 'w') as f:
        yaml.dump(results_summary, f, default_flow_style=False)
    
    logger.info(f"\n Results saved to {results_path}")
    
    # Print summary
    logger.info("\n" + "="*80)
    logger.info("TRAINING COMPLETE - RESULTS SUMMARY")
    logger.info("="*80)
    logger.info(f"Ensemble ROC-AUC: {ensemble_results['roc_auc']:.4f}")
    logger.info(f"Ensemble F1 Score: {ensemble_results['f1']:.4f}")
    logger.info(f"Ensemble Precision: {ensemble_results['precision']:.4f}")
    logger.info(f"Ensemble Recall: {ensemble_results['recall']:.4f}")
    logger.info("="*80)
    
    return results_summary


def inference_pipeline(data_path: str, config_path: str = None, 
                      models_dir: str = 'outputs/models',
                      artifacts_dir: str = 'outputs/artifacts',
                      output_path: str = None):
    """
    Run inference on new data
    
    Args:
        data_path: Path to new data CSV
        config_path: Path to config YAML (optional)
        models_dir: Directory with trained models
        artifacts_dir: Directory with artifacts
        output_path: Path to save predictions
    """
    logger.info("="*80)
    logger.info("STARTING INFERENCE PIPELINE")
    logger.info("="*80)
    
    # Load data
    logger.info(f"Loading data from {data_path}")
    df = pd.read_csv(data_path)
    logger.info(f"Loaded {len(df)} samples")
    
    # Create inference pipeline
    inference_config = InferenceConfig(config_path)
    inference_config.models_dir = models_dir
    inference_config.artifacts_dir = artifacts_dir
    
    pipeline = InferencePipeline(inference_config)
    pipeline.load_artifacts()
    
    # Run predictions
    logger.info("Generating predictions...")
    predictions = pipeline.batch_predict(df)
    
    # Combine with input
    results = pd.concat([df, predictions], axis=1)
    
    # Save predictions
    if output_path is None:
        output_path = f"predictions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    results.to_csv(output_path, index=False)
    logger.info(f"Predictions saved to {output_path}")
    
    # Log with monitor
    monitor = ModelMonitor()
    stats = monitor.log_predictions(df, predictions)
    
    # Print summary
    logger.info("\n" + "="*80)
    logger.info("INFERENCE COMPLETE - SUMMARY")
    logger.info("="*80)
    logger.info(f"Total predictions: {stats['num_samples']}")
    logger.info(f"Positive rate: {stats['positive_rate']:.2%}")
    logger.info(f"Average probability: {stats['avg_probability']:.4f}")
    logger.info(f"Risk distribution: {stats['risk_level_distribution']}")
    logger.info("="*80)
    
    return results


def evaluate_model(test_data_path: str, 
                   models_dir: str = 'outputs/models',
                   artifacts_dir: str = 'outputs/artifacts'):
    """
    Evaluate model on labeled test data
    
    Args:
        test_data_path: Path to test data CSV with labels
        models_dir: Directory with trained models
        artifacts_dir: Directory with artifacts
    """
    logger.info("="*80)
    logger.info("EVALUATING MODEL ON TEST DATA")
    logger.info("="*80)
    
    # Load data
    df = pd.read_csv(test_data_path)
    y_true = df['target']
    df_features = df.drop(columns=['target'])
    
    # Create inference pipeline
    inference_config = InferenceConfig()
    inference_config.models_dir = models_dir
    inference_config.artifacts_dir = artifacts_dir
    
    pipeline = InferencePipeline(inference_config)
    pipeline.load_artifacts()
    
    # Get predictions
    y_proba = pipeline.predict_proba(df_features)
    y_pred = (y_proba >= 0.5).astype(int)
    
    # Compute metrics
    from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix
    
    roc_auc = roc_auc_score(y_true, y_proba)
    cm = confusion_matrix(y_true, y_pred)
    
    logger.info("\nClassification Report:")
    logger.info("\n" + classification_report(y_true, y_pred))
    
    logger.info(f"\nROC-AUC Score: {roc_auc:.4f}")
    logger.info(f"\nConfusion Matrix:")
    logger.info(f"\n{cm}")
    
    return {
        'roc_auc': roc_auc,
        'confusion_matrix': cm.tolist(),
        'classification_report': classification_report(y_true, y_pred, output_dict=True)
    }


def main():
    parser = argparse.ArgumentParser(description='DeFi Credit Risk MLOps Pipeline')
    parser.add_argument('mode', choices=['train', 'predict', 'evaluate'],
                       help='Pipeline mode')
    parser.add_argument('--data', required=True, help='Path to data CSV')
    parser.add_argument('--config', help='Path to config YAML')
    parser.add_argument('--output-dir', default='outputs', help='Output directory')
    parser.add_argument('--models-dir', default='outputs/models', help='Models directory')
    parser.add_argument('--artifacts-dir', default='outputs/artifacts', help='Artifacts directory')
    parser.add_argument('--subset-size', type=int, help='Subset size for training data')
    parser.add_argument('--output', help='Output path for predictions')
    
    args = parser.parse_args()
    
    try:
        if args.mode == 'train':
            train_pipeline(args.data, args.config, args.output_dir, args.subset_size)
            
        elif args.mode == 'predict':
            inference_pipeline(
                args.data, 
                args.config,
                args.models_dir,
                args.artifacts_dir,
                args.output
            )
            
        elif args.mode == 'evaluate':
            evaluate_model(
                args.data,
                args.models_dir,
                args.artifacts_dir
            )
        
        logger.info("\n Pipeline completed successfully!")
        
    except Exception as e:
        logger.error(f"Pipeline failed with error: {str(e)}", exc_info=True)
        raise


if __name__ == '__main__':
    main()
