
import pandas as pd
import numpy as np
import logging
from inference import InferencePipeline, InferenceConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify():
    # Load pipeline
    config = InferenceConfig()
    config.models_dir = 'outputs/models'
    config.artifacts_dir = 'outputs/artifacts'
    
    pipeline = InferencePipeline(config)
    pipeline.load_artifacts()
    
    # 1. Manual Safe Sample
    manual_data = {
        "incoming_tx_count": 500,
        "outgoing_tx_count": 450,
        "wallet_age": 63072000,
        "total_balance_eth": 100.0,
        "max_eth_ever": 150.0,
        "min_eth_ever": 80.0,
        "incoming_tx_sum_eth": 2000.0,
        "outgoing_tx_sum_eth": 1500.0,
        "outgoing_tx_avg_eth": 3.33,
        "total_gas_paid_eth": 2.5,
        "risky_tx_count": 0,
        "total_available_borrows_eth": 400.0,
        "total_collateral_eth": 500.0,
        "repay_amount_sum_eth": 80.0,
        "borrow_amount_sum_eth": 50.0,
        "borrow_count": 5,
        "liquidation_count": 0,
        "risk_factor": 0.05,
        "avg_risk_factor": 0.04,
        "market_natr": 0.01,
        "market_ht_trendmode": 1.0,
        "borrow_timestamp": 1737590400,
        "last_tx_timestamp": 1737590400
    }
    df_manual = pd.DataFrame([manual_data])
    pred_manual = pipeline.predict_with_confidence(df_manual)
    print("\n--- Manual Safe Sample ---")
    print(pred_manual.iloc[0])

    # 2. Real Safe Sample from Test Set
    print("\n--- Real Test Data Samples ---")
    try:
        # Load a chunk of training data to find a real 'Safe' (target=0) example
        df_raw = pd.read_parquet('training_data.parquet')
        
        # Filter for Safe wallets
        df_safe = df_raw[df_raw['target'] == 0].head(1)
        
        # We need to pass it through the same 'API Filter' we added to data_preparation
        # because the inference pipeline expects ONLY those columns to be present/relevant
        # (Actually inference pipeline reindexes, but let's emulate API input)
        api_cols = list(manual_data.keys())
        df_safe_input = df_safe[api_cols]
        
        pred_safe = pipeline.predict_with_confidence(df_safe_input)
        print("Real Safe Sample Prediction:")
        print(pred_safe.iloc[0])
        
        # Filter for Risky wallets
        df_risky = df_raw[df_raw['target'] == 1].head(1)
        df_risky_input = df_risky[api_cols]
        
        pred_risky = pipeline.predict_with_confidence(df_risky_input)
        print("\nReal Risky Sample Prediction:")
        print(pred_risky.iloc[0])
        
    except Exception as e:
        print(f"Failed to load real data: {e}")

if __name__ == "__main__":
    verify()
