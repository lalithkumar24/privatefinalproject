#!/usr/bin/env python3
"""
Enhanced Parquet Random Row Extractor with Feature Engineering
================================================================
Extract random rows from Parquet datasets and apply DeFi-specific 
feature engineering from data_preparation.py

Author: Integration with Lalith Kumar's data_preparation.py
Last Edit: 02/02/2026
"""

import argparse
import json
import sys
import random
import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import List, Dict, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import FeatureEngineering from data_preparation if available
try:
    from data_preparation import FeatureEngineering
    FEATURE_ENGINEERING_AVAILABLE = True
    logger.info("Feature engineering module loaded successfully")
except ImportError:
    FEATURE_ENGINEERING_AVAILABLE = False
    logger.warning("data_preparation.py not found. Feature engineering disabled.")


# API schema definition - matches the curl example
API_SCHEMA = [
    'incoming_tx_count', 'outgoing_tx_count', 'wallet_age', 'total_balance_eth',
    'max_eth_ever', 'min_eth_ever', 'incoming_tx_sum_eth', 'outgoing_tx_sum_eth',
    'outgoing_tx_avg_eth', 'total_gas_paid_eth', 'risky_tx_count',
    'total_available_borrows_eth', 'total_collateral_eth', 'repay_amount_sum_eth',
    'borrow_amount_sum_eth', 'borrow_count', 'liquidation_count', 'risk_factor',
    'avg_risk_factor', 'market_natr', 'market_ht_trendmode', 'borrow_timestamp',
    'last_tx_timestamp'
]


def get_random_rows_from_parquet(file_path: str, num_rows: int = 1, 
                                apply_features: bool = False,
                                seed: Optional[int] = None) -> List[Dict]:
    """
    Read a Parquet file and return random row(s) with optional feature engineering
    
    Args:
        file_path: Path to the Parquet file
        num_rows: Number of random rows to extract
        apply_features: Whether to apply feature engineering
        seed: Random seed for reproducibility
    
    Returns:
        List of dictionaries containing the random rows
    """
    try:
        # Set random seed if provided
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)
        
        # Read the Parquet file
        logger.info(f"Reading Parquet file: {file_path}")
        df = pd.read_parquet(file_path)
        
        # Check if dataframe is empty
        if df.empty:
            logger.error("The Parquet file is empty")
            sys.exit(1)
        
        logger.info(f"Loaded Parquet file with {len(df)} rows and {len(df.columns)} columns")
        
        # Get random row indices
        if num_rows >= len(df):
            logger.warning(f"Requested {num_rows} rows but only {len(df)} available")
            num_rows = len(df)
            random_indices = list(range(len(df)))
        else:
            random_indices = random.sample(range(len(df)), num_rows)
        
        logger.info(f"Selected {len(random_indices)} random rows: {random_indices}")
        
        # Extract the random rows
        random_rows = df.iloc[random_indices].copy()
        
        # Apply feature engineering if requested
        if apply_features:
            if not FEATURE_ENGINEERING_AVAILABLE:
                logger.error("Feature engineering requested but data_preparation.py not available")
                sys.exit(1)
            
            logger.info("Applying feature engineering from data_preparation.py...")
            try:
                # Apply feature engineering
                engineered_df = FeatureEngineering.engineer_features(random_rows)
                
                # Prepare results with both original and engineered features
                results = []
                for idx, orig_idx in enumerate(random_indices):
                    # Original API-compatible data
                    original_row = random_rows.iloc[idx]
                    api_data = extract_api_fields(original_row)
                    
                    # Engineered features
                    engineered_row = engineered_df.iloc[idx]
                    all_features = convert_special_types(engineered_row.to_dict())
                    
                    # Identify new features added by engineering
                    new_features = {k: v for k, v in all_features.items() 
                                  if k not in api_data}
                    
                    results.append({
                        'row_index': int(orig_idx),
                        'api_input': api_data,
                        'engineered_features': all_features,
                        'new_features': new_features,
                        'feature_count': {
                            'original': len(api_data),
                            'engineered': len(all_features),
                            'new': len(new_features)
                        }
                    })
                
                logger.info(f"Feature engineering complete. Added {len(results[0]['new_features'])} new features")
                return results
                
            except Exception as e:
                logger.error(f"Feature engineering failed: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
                logger.info("Returning original data without feature engineering")
                apply_features = False
        
        # Return without feature engineering (API format only)
        if not apply_features:
            results = []
            for idx, orig_idx in enumerate(random_indices):
                original_row = random_rows.iloc[idx]
                api_data = extract_api_fields(original_row)
                
                results.append({
                    'row_index': int(orig_idx),
                    'api_input': api_data
                })
            return results
        
    except FileNotFoundError:
        logger.error(f"File '{file_path}' not found")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error reading Parquet file: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)


def extract_api_fields(row: pd.Series) -> Dict:
    """
    Extract only API-compatible fields from a row
    
    Args:
        row: Pandas Series representing a row
        
    Returns:
        Dictionary with API-compatible fields
    """
    api_data = {}
    for field in API_SCHEMA:
        if field in row.index:
            value = row[field]
            # Convert to JSON-serializable type
            if pd.isna(value):
                api_data[field] = None
            elif isinstance(value, (np.integer, np.int64, np.int32, np.int16, np.int8)):
                api_data[field] = int(value)
            elif isinstance(value, (np.floating, np.float64, np.float32, np.float16)):
                api_data[field] = float(value)
            elif isinstance(value, np.bool_):
                api_data[field] = bool(value)
            elif isinstance(value, pd.Timestamp):
                api_data[field] = int(value.timestamp())
            else:
                api_data[field] = value
        else:
            logger.warning(f"Field '{field}' not found in data, setting to 0")
            api_data[field] = 0
    
    return api_data


def convert_special_types(data: Dict) -> Dict:
    """
    Convert pandas/numpy special types to JSON-serializable types
    
    Args:
        data: Dictionary with potentially non-serializable values
        
    Returns:
        Dictionary with JSON-serializable values
    """
    converted = {}
    for key, value in data.items():
        # Handle NaN and None
        if pd.isna(value):
            converted[key] = None
        # Handle numpy integers
        elif isinstance(value, (np.integer, np.int64, np.int32, np.int16, np.int8)):
            converted[key] = int(value)
        # Handle numpy floats
        elif isinstance(value, (np.floating, np.float64, np.float32, np.float16)):
            converted[key] = float(value)
        # Handle pandas Timestamp
        elif isinstance(value, pd.Timestamp):
            converted[key] = value.isoformat()
        # Handle numpy bool
        elif isinstance(value, np.bool_):
            converted[key] = bool(value)
        # Handle numpy arrays
        elif isinstance(value, np.ndarray):
            converted[key] = value.tolist()
        else:
            converted[key] = value
    
    return converted


def generate_curl_command(api_data: Dict, base_url: str = "http://localhost:8000/predict") -> str:
    """
    Generate a curl command for the API with the given data
    
    Args:
        api_data: Dictionary with API input data
        base_url: Base URL for the API endpoint
        
    Returns:
        Formatted curl command string
    """
    json_data = json.dumps(api_data, indent=11)
    
    curl_cmd = f'''curl -X POST "{base_url}" \\
     -H "Content-Type: application/json" \\
     -d '{json_data}' '''
    
    return curl_cmd


def print_feature_summary(results: List[Dict], show_curl: bool = False, 
                         base_url: str = "http://localhost:8000/predict"):
    """
    Print a summary of the extracted features
    
    Args:
        results: List of result dictionaries
        show_curl: Whether to show curl command
        base_url: Base URL for curl command
    """
    for i, result in enumerate(results, 1):
        print(f"\n{'='*80}")
        print(f"RANDOM ROW #{i} (Index: {result['row_index']})")
        print(f"{'='*80}")
        
        if 'feature_count' in result:
            print(f"\nFeature Statistics:")
            print(f"  Original features: {result['feature_count']['original']}")
            print(f"  Engineered features: {result['feature_count']['engineered']}")
            print(f"  New features added: {result['feature_count']['new']}")
            
            if result['new_features']:
                print(f"\nNew Features Added by Engineering:")
                for feature, value in list(result['new_features'].items())[:10]:
                    print(f"  {feature}: {value}")
                if len(result['new_features']) > 10:
                    print(f"  ... and {len(result['new_features']) - 10} more features")
        
        if show_curl:
            print(f"\n{'-'*80}")
            print("CURL COMMAND FOR API:")
            print(f"{'-'*80}")
            print(generate_curl_command(result['api_input'], base_url))
        
        print(f"\n{'-'*80}")
        print("API INPUT JSON:")
        print(f"{'-'*80}")
        print(json.dumps(result['api_input'], indent=2))


def main():
    parser = argparse.ArgumentParser(
        description='Extract random rows from Parquet with DeFi feature engineering',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage - extract 1 row
  %(prog)s data.parquet
  
  # Extract with feature engineering
  %(prog)s data.parquet --engineer
  
  # Extract multiple rows
  %(prog)s data.parquet -n 5 --engineer
  
  # Generate curl commands
  %(prog)s data.parquet --engineer --curl
  
  # Save to file
  %(prog)s data.parquet --engineer -o output.json
  
  # Compact JSON output
  %(prog)s data.parquet --compact -o output.json
        """
    )
    
    parser.add_argument(
        'parquet_file',
        type=str,
        help='Path to the Parquet file'
    )
    
    parser.add_argument(
        '-n', '--num-rows',
        type=int,
        default=1,
        help='Number of random rows to extract (default: 1)'
    )
    
    parser.add_argument(
        '-e', '--engineer',
        action='store_true',
        help='Apply feature engineering from data_preparation.py'
    )
    
    parser.add_argument(
        '--curl',
        action='store_true',
        help='Generate curl command for API testing'
    )
    
    parser.add_argument(
        '--api-url',
        type=str,
        default='http://localhost:8000/predict',
        help='API URL for curl command (default: http://localhost:8000/predict)'
    )
    
    parser.add_argument(
        '-c', '--compact',
        action='store_true',
        help='Output compact JSON (single line) instead of pretty-printed'
    )
    
    parser.add_argument(
        '-o', '--output',
        type=str,
        help='Output file path (default: print to stdout)'
    )
    
    parser.add_argument(
        '-s', '--seed',
        type=int,
        help='Random seed for reproducible results'
    )
    
    parser.add_argument(
        '--api-only',
        action='store_true',
        help='Output only API-compatible fields (no row index or metadata)'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Validate file exists
    if not Path(args.parquet_file).exists():
        logger.error(f"File not found: {args.parquet_file}")
        sys.exit(1)
    
    # Get random rows
    results = get_random_rows_from_parquet(
        args.parquet_file,
        num_rows=args.num_rows,
        apply_features=args.engineer,
        seed=args.seed
    )
    
    # Prepare output
    if args.api_only:
        # Output only API data (for piping directly to curl)
        if len(results) == 1:
            output = results[0]['api_input']
        else:
            output = [r['api_input'] for r in results]
    else:
        output = results
    
    # Format JSON
    if args.compact:
        json_output = json.dumps(output, ensure_ascii=False)
    else:
        json_output = json.dumps(output, indent=2, ensure_ascii=False)
    
    # Output to file or stdout
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(json_output)
        logger.info(f"Output written to {args.output}")
        
        # Also print summary if not in api-only mode
        if not args.api_only:
            print_feature_summary(results, show_curl=args.curl, base_url=args.api_url)
    else:
        # Print to stdout
        if args.api_only or not sys.stdout.isatty():
            # If piping or api-only mode, just print JSON
            print(json_output)
        else:
            # Interactive mode - show nice summary
            print_feature_summary(results, show_curl=args.curl, base_url=args.api_url)


if __name__ == '__main__':
    main()
