import pandas as pd
import logging
from inference import InferencePipeline, InferenceConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify_batch():
    print("Verifying Batch Processing Credit Score...")
    
    # Load pipeline
    config = InferenceConfig()
    config.models_dir = 'outputs/models'
    config.artifacts_dir = 'outputs/artifacts'
    # Force batch size small to ensure batch logic is triggered if we were testing larger sets, 
    # but here we just want to see the column existence.
    config.batch_size = 10 
    
    pipeline = InferencePipeline(config)
    try:
        pipeline.load_artifacts()
    except Exception as e:
        print(f"Failed to load artifacts: {e}")
        return

    # Create a dummy input (single wallet for "single details")
    input_data = {
        "incoming_tx_count": 100,
        "outgoing_tx_count": 80,
        "wallet_age": 31536000,
        "total_balance_eth": 10.5,
        "max_eth_ever": 15.0,
        "min_eth_ever": 2.0,
        "incoming_tx_sum_eth": 500.0,
        "outgoing_tx_sum_eth": 450.0,
        "outgoing_tx_avg_eth": 5.625,
        "total_gas_paid_eth": 0.5,
        "risky_tx_count": 5,
        "total_available_borrows_eth": 100.0,
        "total_collateral_eth": 200.0,
        "repay_amount_sum_eth": 50.0,
        "borrow_amount_sum_eth": 60.0,
        "borrow_count": 3,
        "liquidation_count": 0,
        "risk_factor": 0.3,
        "avg_risk_factor": 0.25,
        "market_natr": 0.02,
        "market_ht_trendmode": 1.0,
        "borrow_timestamp": 1737590400,
        "last_tx_timestamp": 1737590400
    }
    
    # Create DataFrame (simulate batch of 1)
    df = pd.DataFrame([input_data])
    
    print("\n--- Running Batch Predict ---")
    results = pipeline.batch_predict(df)
    
    print("Columns in result:", results.columns.tolist())
    
    if 'credit_score' in results.columns:
        score = results['credit_score'].iloc[0]
        print(f"✅ Credit Score found in batch results: {score}")
        print("Full row details:")
        print(results.iloc[0])
    else:
        print("❌ Credit Score NOT found in batch results")

if __name__ == "__main__":
    verify_batch()
