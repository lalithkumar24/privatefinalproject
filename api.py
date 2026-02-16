"""
api_fixed.py
============
Fixed FastAPI REST API with correct model paths and Pydantic V2 compatibility
Author: Lalith Kumar
Last Edit: 29/01/2026
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Optional
from contextlib import asynccontextmanager
import pandas as pd
import numpy as np
import logging
from datetime import datetime
import uvicorn
import os

from inference import InferencePipeline, InferenceConfig, ModelMonitor
from ethereum_wallet_analyzerV2 import AaveCreditAnalyzer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Global variables
pipeline = None
monitor = None
db = None

# Lifespan context manager (replaces deprecated on_event)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global pipeline, monitor, db
    logger.info("Loading inference pipeline...")
    
    try:
        # Initialize Firebase Admin
        import firebase_admin
        from firebase_admin import credentials, firestore
        
        if not firebase_admin._apps:
            # Check for service account file
            cred_path = "serviceAccountKey.json"
            if os.path.exists(cred_path):
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
                db = firestore.client()
                logger.info("Firebase Admin initialized successfully!")
            else:
                logger.warning(f"Firebase service account file not found at {cred_path}. Firestore features will be disabled.")
        else:
             db = firestore.client()

    except Exception as e:
        logger.error(f"Failed to initialize Firebase: {str(e)}")

    try:
        # Configure paths to match your trained models
        config = InferenceConfig()
        config.models_dir = 'outputs/models'  # Fixed path
        config.artifacts_dir = 'outputs/artifacts'  # Fixed path
        
        # Check if models exist
        if not os.path.exists(config.models_dir):
            logger.warning(f"Models directory not found: {config.models_dir}")
            logger.warning("Please train models first: python main.py train --data training_data.parquet")
        elif not os.path.exists(config.artifacts_dir):
            logger.warning(f"Artifacts directory not found: {config.artifacts_dir}")
            logger.warning("Please train models first: python main.py train --data training_data.parquet")
        else:
            pipeline = InferencePipeline(config)
            pipeline.load_artifacts()
            monitor = ModelMonitor()
            logger.info("Pipeline loaded successfully!")
            
    except Exception as e:
        logger.error(f"Failed to load pipeline: {str(e)}")
        logger.warning("API will start but predictions will fail until models are trained")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")

# Initialize FastAPI with lifespan
app = FastAPI(
    title="DeFi Credit Risk API",
    description="Rank-Based Ensemble for Credit Risk Prediction",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models (V2 compatible)
class WalletFeatures(BaseModel):
    """Input features for a single wallet"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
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
        }
    )
    
    incoming_tx_count: float = Field(..., description="Number of incoming transactions")
    outgoing_tx_count: float = Field(..., description="Number of outgoing transactions")
    wallet_age: float = Field(..., description="Wallet age in seconds")
    total_balance_eth: float = Field(..., description="Current ETH balance")
    max_eth_ever: float = Field(..., description="Maximum ETH ever held")
    min_eth_ever: float = Field(..., description="Minimum ETH ever held")
    incoming_tx_sum_eth: float = Field(..., description="Total ETH received")
    outgoing_tx_sum_eth: float = Field(..., description="Total ETH sent")
    outgoing_tx_avg_eth: float = Field(..., description="Average ETH per outgoing tx")
    total_gas_paid_eth: float = Field(..., description="Total gas paid")
    risky_tx_count: float = Field(..., description="Number of risky transactions")
    total_available_borrows_eth: Optional[float] = Field(0.0, description="Available to borrow")
    total_collateral_eth: Optional[float] = Field(0.0, description="Total collateral")
    repay_amount_sum_eth: float = Field(..., description="Total repayments")
    borrow_amount_sum_eth: float = Field(..., description="Total borrows")
    borrow_count: float = Field(..., description="Number of borrows")
    liquidation_count: float = Field(..., description="Number of liquidations")
    risk_factor: float = Field(..., description="Current risk factor")
    avg_risk_factor: float = Field(..., description="Average risk factor")
    market_natr: float = Field(..., description="Market NATR indicator")
    market_ht_trendmode: float = Field(..., description="Market trend mode")
    borrow_timestamp: float = Field(..., description="Borrow timestamp")
    last_tx_timestamp: float = Field(..., description="Last transaction timestamp")


class PredictionResponse(BaseModel):
    """Response model for predictions"""
    prediction: int = Field(..., description="Binary prediction (0=safe, 1=risky)")
    probability: float = Field(..., description="Risk probability [0-1]")
    risk_level: str = Field(..., description="Risk category")
    confidence: float = Field(..., description="Prediction confidence")
    credit_score: int = Field(..., description="Credit score [300-850]")
    max_ltv: float = Field(..., description="Recommended Maximum LTV")
    recommended_collateral_ratio: float = Field(..., description="Recommended Collateral Ratio")
    timestamp: str = Field(..., description="Prediction timestamp")


class BatchPredictionRequest(BaseModel):
    """Batch prediction request"""
    wallets: List[WalletFeatures]


class AnalyzeRequest(BaseModel):
    """Request model for wallet analysis"""
    address: str = Field(..., description="Ethereum wallet address", pattern=r"^0x[a-fA-F0-9]{40}$")


class BatchPredictionResponse(BaseModel):
    """Batch prediction response"""
    predictions: List[PredictionResponse]
    total_count: int
    risky_count: int
    avg_probability: float


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    models_loaded: bool
    models_dir: str
    artifacts_dir: str
    timestamp: str


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - health check"""
    return HealthResponse(
        status="healthy" if pipeline is not None else "models_not_loaded",
        version="2.0.0",
        models_loaded=pipeline is not None,
        models_dir="outputs/models",
        artifacts_dir="outputs/artifacts",
        timestamp=datetime.now().isoformat()
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Detailed health check"""
    models_exist = os.path.exists('outputs/models') and len(os.listdir('outputs/models')) > 0
    artifacts_exist = os.path.exists('outputs/artifacts')
    
    if not models_exist or not artifacts_exist:
        status = "models_not_trained"
        message = "Please train models first: python main.py train --data training_data.parquet"
    elif pipeline is None:
        status = "models_not_loaded"
        message = "Models exist but failed to load"
    else:
        status = "healthy"
        message = "All systems operational"
    
    response = HealthResponse(
        status=status,
        version="2.0.0",
        models_loaded=pipeline is not None,
        models_dir="outputs/models",
        artifacts_dir="outputs/artifacts",
        timestamp=datetime.now().isoformat()
    )
    
    if status != "healthy":
        logger.warning(message)
    
    return response



@app.post("/predict", response_model=PredictionResponse)
async def predict_single(
    wallet: WalletFeatures,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None)
):
    """
    Predict credit risk for a single wallet
    
    Returns:
        Prediction with probability and risk level
    """
    if pipeline is None:
        raise HTTPException(
            status_code=503, 
            detail="Models not loaded. Please train models first: python main.py train --data training_data.parquet"
        )
    
    try:
        # Convert to DataFrame
        df = pd.DataFrame([wallet.model_dump()])
        
        # Get prediction
        result = pipeline.predict_with_confidence(df)
        
        # Calculate Dynamic Collateral
        # Logic: Higher Score -> Higher LTV (Lower Collateral Ratio)
        score = int(result['credit_score'].iloc[0])
        
        if score >= 750:
            max_ltv = 0.80  # 80% LTV
            rec_collateral = 1.25 # 125%
        elif score >= 700:
            max_ltv = 0.75
            rec_collateral = 1.33
        elif score >= 650:
            max_ltv = 0.70
            rec_collateral = 1.43
        elif score >= 600:
            max_ltv = 0.60
            rec_collateral = 1.67
        elif score >= 500:
            max_ltv = 0.50
            rec_collateral = 2.00
        else:
            max_ltv = 0.0 # Rejected
            rec_collateral = 0.0 # N/A
            
        response = PredictionResponse(
            prediction=int(result['prediction'].iloc[0]),
            probability=float(result['probability'].iloc[0]),
            risk_level=str(result['risk_level'].iloc[0]),
            confidence=float(result['confidence'].iloc[0]),
            credit_score=score,
            max_ltv=max_ltv,
            recommended_collateral_ratio=rec_collateral,
            timestamp=datetime.now().isoformat()
        )
        
        # Log prediction in background

        # Log prediction in background
        if monitor:
            background_tasks.add_task(
                monitor.log_predictions,
                df,
                result,
                f"single_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )

        # Store in Firestore if authenticated
        if authorization and authorization.startswith("Bearer "):
            token = authorization.split("Bearer ")[1]
            try:
                from firebase_admin import auth
                decoded_token = auth.verify_id_token(token)
                uid = decoded_token['uid']
                
                if db:
                    doc_ref = db.collection('users').document(uid).collection('predictions').document()
                    doc_ref.set(response.model_dump())
                    logger.info(f"Prediction saved to Firestore for user {uid}")
            except Exception as e:
                logger.error(f"Failed to save prediction to Firestore: {str(e)}")
        
        return response
        
    except Exception as e:
        logger.error(f"Prediction failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.post("/predict/wallet", response_model=PredictionResponse)
async def predict_wallet_address(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None)
):
    """
    Analyze an Ethereum wallet address and predict credit risk
    """
    if pipeline is None:
        raise HTTPException(
            status_code=503, 
            detail="Models not loaded. Please train models first"
        )
    
    try:
        # 1. Fetch data from on-chain sources
        logger.info(f"Analyzing wallet: {request.address}")
        analyzer = AaveCreditAnalyzer()
        
        # This might take a few seconds, so we run it synchronously here
        # For production, this should be offloaded to a worker queue
        wallet_data = analyzer.analyze(request.address)
        
        # 2. Convert to WalletFeatures (validation)
        features = WalletFeatures(**wallet_data)
        
        # 3. Create DataFrame for inference
        df = pd.DataFrame([features.model_dump()])
        
        # 4. Run Inference
        result = pipeline.predict_with_confidence(df)
        
        # 5. Logic for Dynamic Collateral (duplicated from predict_single)
        score = int(result['credit_score'].iloc[0])
        
        if score >= 750:
            max_ltv = 0.80
            rec_collateral = 1.25
        elif score >= 700:
            max_ltv = 0.75
            rec_collateral = 1.33
        elif score >= 650:
            max_ltv = 0.70
            rec_collateral = 1.43
        elif score >= 600:
            max_ltv = 0.60
            rec_collateral = 1.67
        elif score >= 500:
            max_ltv = 0.50
            rec_collateral = 2.00
        else:
            max_ltv = 0.0
            rec_collateral = 0.0
            
        response = PredictionResponse(
            prediction=int(result['prediction'].iloc[0]),
            probability=float(result['probability'].iloc[0]),
            risk_level=str(result['risk_level'].iloc[0]),
            confidence=float(result['confidence'].iloc[0]),
            credit_score=score,
            max_ltv=max_ltv,
            recommended_collateral_ratio=rec_collateral,
            timestamp=datetime.now().isoformat()
        )
        
        # 6. Log and Store
        if monitor:
            background_tasks.add_task(
                monitor.log_predictions,
                df,
                result,
                f"wallet_{request.address[:6]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )

        if authorization and authorization.startswith("Bearer "):
            token = authorization.split("Bearer ")[1]
            try:
                from firebase_admin import auth
                decoded_token = auth.verify_id_token(token)
                uid = decoded_token['uid']
                
                if db:
                    doc_ref = db.collection('users').document(uid).collection('predictions').document()
                    # Add address to the stored data
                    store_data = response.model_dump()
                    store_data['wallet_address'] = request.address
                    doc_ref.set(store_data)
                    logger.info(f"Prediction saved to Firestore for user {uid}")
            except Exception as e:
                logger.error(f"Failed to save prediction to Firestore: {str(e)}")
        
        return response

    except Exception as e:
        logger.error(f"Wallet analysis failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/predict/batch", response_model=BatchPredictionResponse)
async def predict_batch(
    request: BatchPredictionRequest,
    background_tasks: BackgroundTasks
):
    """
    Predict credit risk for multiple wallets
    
    Returns:
        Batch predictions with summary statistics
    """
    if pipeline is None:
        raise HTTPException(
            status_code=503, 
            detail="Models not loaded. Please train models first"
        )
    
    try:
        # Convert to DataFrame
        df = pd.DataFrame([w.model_dump() for w in request.wallets])
        
        # Get predictions
        results = pipeline.batch_predict(df)
        
        # Format response
        predictions = [
            PredictionResponse(
                prediction=int(row['prediction']),
                probability=float(row['probability']),
                risk_level=str(row['risk_level']),
                confidence=float(row['confidence']),
                credit_score=int(row['credit_score']),
                timestamp=datetime.now().isoformat()
            )
            for _, row in results.iterrows()
        ]
        
        response = BatchPredictionResponse(
            predictions=predictions,
            total_count=len(predictions),
            risky_count=int(results['prediction'].sum()),
            avg_probability=float(results['probability'].mean())
        )
        
        # Log predictions in background
        if monitor:
            background_tasks.add_task(
                monitor.log_predictions,
                df,
                results,
                f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )
        
        return response
        
    except Exception as e:
        logger.error(f"Batch prediction failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.get("/stats")
async def get_stats():
    """Get prediction statistics from recent batches"""
    try:
        import yaml
        
        if not monitor:
            return {"message": "Monitoring not enabled"}
        
        stats_dir = monitor.predictions_dir
        if not os.path.exists(stats_dir):
            return {"message": "No statistics available yet"}
            
        stats_files = [f for f in os.listdir(stats_dir) if f.startswith('stats_')]
        
        if not stats_files:
            return {"message": "No statistics available yet"}
        
        # Get most recent stats
        latest_stats_file = max(stats_files)
        stats_path = os.path.join(stats_dir, latest_stats_file)
        
        with open(stats_path, 'r') as f:
            stats = yaml.safe_load(f)
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@app.get("/models/info")
async def get_model_info():
    """Get information about loaded models"""
    if pipeline is None:
        return {
            "status": "models_not_loaded",
            "message": "Please train models first: python main.py train --data training_data.parquet",
            "models_dir": "outputs/models",
            "artifacts_dir": "outputs/artifacts"
        }
    
    try:
        return {
            "ensemble_type": "rank_based",
            "base_models": list(pipeline.models.keys()),
            "num_features": len(pipeline.feature_names) if pipeline.feature_names else None,
            "metadata": pipeline.metadata if pipeline.metadata else None,
            "models_dir": "outputs/models",
            "artifacts_dir": "outputs/artifacts"
        }
    except Exception as e:
        logger.error(f"Failed to get model info: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get info: {str(e)}")


if __name__ == "__main__":
    # Check if models are trained before starting
    if not os.path.exists('outputs/models') or not os.listdir('outputs/models'):
        logger.error("="*80)
        logger.error("MODELS NOT FOUND!")
        logger.error("="*80)
        logger.error("Please train models first:")
        logger.error("  python main.py train --data training_data.parquet --config config.yaml --output-dir outputs")
        logger.error("")
        logger.error("The API will start but predictions will fail until models are trained.")
        logger.error("="*80)
        input("Press Enter to continue anyway, or Ctrl+C to exit...")
    
    # Run with: python api_fixed.py
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )