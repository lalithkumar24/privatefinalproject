import os
import json
from ethereum_wallet_analyzerV2 import AaveCreditAnalyzer

def test_analyzer():
    analyzer = AaveCreditAnalyzer()
    # Use a known Aave V3 user address (randomly picked from recent txs or a whale)
    # This address is a large Aave V3 user
    address = "0x8ffc4153926673de5e6129845511dc752c0da0c3" 
    
    print(f"Analyzing {address}...")
    try:
        result = analyzer.analyze(address)
        print("Analysis successful!")
        print(json.dumps(result, indent=2))
        
        if "repay_amount_sum_eth" in result:
            print(f"SUCCESS: Found repay_amount_sum_eth: {result['repay_amount_sum_eth']}")
        else:
            print("FAILURE: repay_amount_sum_eth not found in result")
            
    except Exception as e:
        print(f"Analysis failed: {e}")

if __name__ == "__main__":
    test_analyzer()
