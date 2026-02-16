
import pandas as pd
import pickle
import logging
from data_preparation import FeatureEngineering

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_feature_mismatch():
    # Load feature names
    with open('outputs/artifacts/feature_names.pkl', 'rb') as f:
        feature_names = pickle.load(f)
    print(f"Trained model expects {len(feature_names)} features.")
    
    # Create sample input dataframe (matching API input)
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
    df = pd.DataFrame([input_data])
    
    # Engineer features
    df_engineered = FeatureEngineering.engineer_features(df)
    print(f"FeatureEngineering produces {len(df_engineered.columns)} features.")
    
    # Check for missing
    missing = [f for f in feature_names if f not in df_engineered.columns]
    print(f"Missing features ({len(missing)}):")
    print(missing[:20]) # Print first 20
    
    # Check for extra
    extra = [f for f in df_engineered.columns if f not in feature_names]
    print(f"Extra interactions ({len(extra)}):")
    print(extra[:5])

if __name__ == "__main__":
    check_feature_mismatch()
