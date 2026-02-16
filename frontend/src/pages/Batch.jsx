import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { predictBatch } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/common/Card';
import { Button } from '../components/common/Button';
import { RiskBadge } from '../components/common/RiskBadge';
import { Loader2, Upload, Trash2, Filter } from 'lucide-react';

const SAMPLE_BATCH = [
    {
        "incoming_tx_count": 100, "outgoing_tx_count": 80, "wallet_age": 31536000, "total_balance_eth": 10.5,
        "max_eth_ever": 15.0, "min_eth_ever": 2.0, "incoming_tx_sum_eth": 500.0, "outgoing_tx_sum_eth": 450.0,
        "outgoing_tx_avg_eth": 5.625, "total_gas_paid_eth": 0.5, "risky_tx_count": 5,
        "total_available_borrows_eth": 100.0, "total_collateral_eth": 200.0, "repay_amount_sum_eth": 50.0,
        "borrow_amount_sum_eth": 60.0, "borrow_count": 3, "liquidation_count": 0, "risk_factor": 0.3,
        "avg_risk_factor": 0.25, "market_natr": 0.02, "market_ht_trendmode": 1.0,
        "borrow_timestamp": 1737590400, "last_tx_timestamp": 1737590400
    },
    {
        "incoming_tx_count": 20, "outgoing_tx_count": 5, "wallet_age": 1000, "total_balance_eth": 0.1,
        "max_eth_ever": 0.5, "min_eth_ever": 0.0, "incoming_tx_sum_eth": 1.0, "outgoing_tx_sum_eth": 0.9,
        "outgoing_tx_avg_eth": 0.18, "total_gas_paid_eth": 0.1, "risky_tx_count": 2,
        "total_available_borrows_eth": 1.0, "total_collateral_eth": 2.0, "repay_amount_sum_eth": 0.0,
        "borrow_amount_sum_eth": 0.5, "borrow_count": 1, "liquidation_count": 0, "risk_factor": 0.85,
        "avg_risk_factor": 0.8, "market_natr": 0.02, "market_ht_trendmode": 1.0,
        "borrow_timestamp": 1737590400, "last_tx_timestamp": 1737590400
    }
];

export default function Batch() {
    const [jsonInput, setJsonInput] = useState('');
    const [results, setResults] = useState(null);
    const [filter, setFilter] = useState('all'); // all, safe, high

    const mutation = useMutation({
        mutationFn: predictBatch,
        onSuccess: (data) => setResults(data),
    });

    const handlePredict = () => {
        try {
            const wallets = JSON.parse(jsonInput);
            if (!Array.isArray(wallets)) throw new Error("Input must be an array");
            mutation.mutate(wallets);
        } catch (e) {
            alert("Invalid JSON format");
        }
    };

    const loadSample = () => {
        setJsonInput(JSON.stringify(SAMPLE_BATCH, null, 2));
    };

    const filteredPredictions = results?.predictions.filter(p => {
        if (filter === 'all') return true;
        if (filter === 'safe') return p.risk_level === 'safe';
        if (filter === 'risky') return p.risk_level !== 'safe'; // Simplified
        return true;
    });

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold text-text-primary">Batch Analysis</h2>
                <div className="flex gap-2">
                    <Button variant="secondary" onClick={loadSample} size="sm">Load Sample</Button>
                    <Button onClick={handlePredict} isLoading={mutation.isPending} disabled={!jsonInput}>
                        Run Analysis
                    </Button>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Input Section */}
                <Card className="lg:col-span-1 h-[600px] flex flex-col">
                    <CardHeader>
                        <CardTitle>Batch Input (JSON)</CardTitle>
                    </CardHeader>
                    <div className="flex-1 p-0 relative">
                        <textarea
                            className="w-full h-full bg-surfaceHighlight/20 p-4 font-mono text-xs text-text-secondary resize-none focus:outline-none"
                            value={jsonInput}
                            onChange={(e) => setJsonInput(e.target.value)}
                            placeholder="Paste JSON array of wallet objects here..."
                        />
                    </div>
                </Card>

                {/* Results Section */}
                <div className="lg:col-span-2 space-y-6">
                    {results && (
                        <div className="grid grid-cols-3 gap-4">
                            <div className="bg-surface border border-slate-700 p-4 rounded-xl">
                                <p className="text-text-muted text-xs uppercase">Total Processed</p>
                                <p className="text-2xl font-bold text-text-primary">{results.total_count}</p>
                            </div>
                            <div className="bg-surface border border-slate-700 p-4 rounded-xl">
                                <p className="text-text-muted text-xs uppercase">Risky Wallets</p>
                                <p className="text-2xl font-bold text-rose-400">{results.risky_count}</p>
                            </div>
                            <div className="bg-surface border border-slate-700 p-4 rounded-xl">
                                <p className="text-text-muted text-xs uppercase">Avg Probability</p>
                                <p className="text-2xl font-bold text-amber-400">{(results.avg_probability * 100).toFixed(1)}%</p>
                            </div>
                        </div>
                    )}

                    <Card className="min-h-[400px]">
                        <CardHeader className="flex flex-row items-center justify-between py-4">
                            <CardTitle>Results</CardTitle>
                            <div className="flex gap-2">
                                <Button
                                    size="sm"
                                    variant={filter === 'all' ? 'primary' : 'ghost'}
                                    onClick={() => setFilter('all')}
                                >
                                    All
                                </Button>
                                <Button
                                    size="sm"
                                    variant={filter === 'risky' ? 'danger' : 'ghost'}
                                    onClick={() => setFilter('risky')}
                                >
                                    Risky Only
                                </Button>
                            </div>
                        </CardHeader>
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-sm">
                                <thead className="bg-surfaceHighlight/50 text-text-muted uppercase text-xs">
                                    <tr>
                                        <th className="px-6 py-3">#</th>
                                        <th className="px-6 py-3">Risk Level</th>
                                        <th className="px-6 py-3">Probability</th>
                                        <th className="px-6 py-3">Confidence</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-700/50">
                                    {filteredPredictions?.map((row, idx) => (
                                        <tr key={idx} className="hover:bg-surfaceHighlight/20 transition-colors">
                                            <td className="px-6 py-3 font-mono text-text-secondary">{idx + 1}</td>
                                            <td className="px-6 py-3">
                                                <RiskBadge level={row.risk_level} />
                                            </td>
                                            <td className="px-6 py-3 font-medium text-text-primary">
                                                {(row.probability * 100).toFixed(1)}%
                                            </td>
                                            <td className="px-6 py-3 text-text-muted">
                                                {(row.confidence * 100).toFixed(1)}%
                                            </td>
                                        </tr>
                                    ))}
                                    {!results && (
                                        <tr>
                                            <td colSpan={4} className="px-6 py-10 text-center text-text-muted">
                                                No results yet. Run a batch analysis to see details.
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </Card>
                </div>
            </div>
        </div>
    );
}
