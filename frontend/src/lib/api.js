import axios from 'axios';

const API_URL = 'http://localhost:8000';

// Initialize from localStorage
let isDemoMode = localStorage.getItem('demo_mode') === 'true';

export const setDemoMode = (enabled) => {
    isDemoMode = enabled;
    localStorage.setItem('demo_mode', enabled);
    console.log(`Demo Mode: ${enabled ? 'ON' : 'OFF'}`);
};

export const getDemoMode = () => isDemoMode;

// Mock Data
const MOCK_STATS = {
    total_predictions: 1250,
    risky_predictions: 180,
    avg_risk_probability: 0.15,
    recent_trend: [
        { date: '2023-01-01', risk_avg: 0.2 },
        { date: '2023-01-02', risk_avg: 0.18 },
        { date: '2023-01-03', risk_avg: 0.22 },
        { date: '2023-01-04', risk_avg: 0.15 },
        { date: '2023-01-05', risk_avg: 0.12 },
    ]
};

const MOCK_PREDICTION_SAFE = {
    prediction: 0,
    probability: 0.12,
    risk_level: "safe",
    confidence: 0.95,
    timestamp: new Date().toISOString()
};

const MOCK_PREDICTION_RISKY = {
    prediction: 1,
    probability: 0.88,
    risk_level: "high",
    confidence: 0.92,
    timestamp: new Date().toISOString()
};

// API Functions
export const checkHealth = async () => {
    if (isDemoMode) return { status: 'healthy', version: '2.0.0 (Demo)', models_loaded: true };
    try {
        const { data } = await axios.get(`${API_URL}/health`, { timeout: 2000 });
        return data;
    } catch (error) {
        console.warn("API Unreachable, falling back to potential demo mode triggers.");
        throw error;
    }
};

export const getModelInfo = async () => {
    if (isDemoMode) {
        return {
            ensemble_type: "rank_based",
            base_models: ["RandomForest", "XGBoost", "R-GCN"],
            metadata: { description: "Demo Ensemble" }
        };
    }
    const { data } = await axios.get(`${API_URL}/models/info`);
    return data;
};

export const getStats = async () => {
    if (isDemoMode) return MOCK_STATS;
    const { data } = await axios.get(`${API_URL}/stats`);
    return data;
};


export const predictWallet = async ({ features, token }) => {
    if (isDemoMode) {
        // Basic logic to return safe/risky based on feature hints or random
        await new Promise(r => setTimeout(r, 1000)); // Simulate delay
        if (features.risk_factor > 0.7 || features.risky_tx_count > 5) {
            return MOCK_PREDICTION_RISKY;
        }
        return MOCK_PREDICTION_SAFE;
    }


    const config = {
        headers: {
            'Content-Type': 'application/json'
        }
    };

    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }

    const { data } = await axios.post(`${API_URL}/predict`, features, config);
    return data;
};

export const analyzeWallet = async ({ address, token }) => {
    if (isDemoMode) {
        await new Promise(r => setTimeout(r, 2000)); // Simulate longer delay for analysis
        // Deterministic mock based on address string length or something
        if (address.toLowerCase().endsWith('1') || address.toLowerCase().endsWith('a')) {
            return MOCK_PREDICTION_RISKY;
        }
        return MOCK_PREDICTION_SAFE;
    }

    const config = {
        headers: {
            'Content-Type': 'application/json'
        }
    };

    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }

    const { data } = await axios.post(`${API_URL}/predict/wallet`, { address }, config);
    return data;
};

export const predictBatch = async (wallets) => {
    if (isDemoMode) {
        await new Promise(r => setTimeout(r, 1500));
        return {
            predictions: wallets.map(w =>
                (w.risk_factor > 0.7) ? { ...MOCK_PREDICTION_RISKY } : { ...MOCK_PREDICTION_SAFE }
            ),
            total_count: wallets.length,
            risky_count: wallets.filter(w => w.risk_factor > 0.7).length,
            avg_probability: 0.45
        };
    }
    const { data } = await axios.post(`${API_URL}/predict/batch`, { wallets });
    return data;
};
