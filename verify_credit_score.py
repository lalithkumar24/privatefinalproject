import pandas as pd
import numpy as np
import logging
from inference import InferencePipeline, InferenceConfig, FeatureEngineering

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify_credit_score_logic():
    print("Verifying Credit Score Calculation...")

    # Mock Pipeline to test logic without loading full models if possible, 
    # but we need predict_proba to work. 
    # Actually, let's just use the real pipeline but mock the probability output 
    # or just run it and check the math.

    config = InferenceConfig()
    config.models_dir = 'outputs/models'
    config.artifacts_dir = 'outputs/artifacts'
    pipeline = InferencePipeline(config)
    try:
        pipeline.load_artifacts()
    except Exception as e:
        print(f"Coult not load artifacts, checking logic manually might require mocking. Error: {e}")
        return

    # Create a dummy input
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
        "liquidation_count": 1, # Has liquidation -> Higher stress
        "risk_factor": 0.8,     # High risk -> Higher stress
        "avg_risk_factor": 0.25,
        "market_natr": 0.02,
        "market_ht_trendmode": 1.0,
        "borrow_timestamp": 1737590400,
        "last_tx_timestamp": 1737590400
    }
    df = pd.DataFrame([input_data])

    # 1. Run prediction
    results = pipeline.predict_with_confidence(df)
    
    # 2. Extract values
    proba = results['probability'].iloc[0]
    score = results['credit_score'].iloc[0]
    
    # 3. Calculate expected score manually
    # We need the exact stress score calculated by FeatureEngineering
    df_eng = FeatureEngineering.engineer_features(df)
    stress = df_eng['financial_stress_score'].iloc[0]
    stress = np.clip(stress, 0, 1)
    
    expected_score = 850 - (0.7 * proba + 0.3 * stress) * 550
    expected_score = int(expected_score)
    
    print(f"\n--- Results ---")
    print(f"Probability (p_rank): {proba:.4f}")
    print(f"Financial Stress:     {stress:.4f}")
    print(f"Calculated Score:     {score}")
    print(f"Expected Score:       {expected_score}")
    
    if score == expected_score:
        print("✅ Credit Score logic verification PASSED")
    else:
        print("❌ Credit Score logic verification FAILED")
        print(f"Difference: {score - expected_score}")
        
    # Check boundaries
    print("\nChecking range [300, 850]...")
    if 300 <= score <= 850:
        print("✅ Score is within valid range")
    else:
        print(f"❌ Score {score} is out of range")

if __name__ == "__main__":
    verify_credit_score_logic()
