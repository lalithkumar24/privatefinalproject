import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../common/Card';
import { Input } from '../common/Input';
import { Button } from '../common/Button';
import { Play, FileJson, LayoutGrid, Wallet } from 'lucide-react';

const INITIAL_STATE = {
    incoming_tx_count: 100,
    outgoing_tx_count: 80,
    wallet_age: 31536000,
    total_balance_eth: 10.5,
    max_eth_ever: 15.0,
    min_eth_ever: 2.0,
    incoming_tx_sum_eth: 500.0,
    outgoing_tx_sum_eth: 450.0,
    outgoing_tx_avg_eth: 5.625,
    total_gas_paid_eth: 0.5,
    risky_tx_count: 5,
    total_available_borrows_eth: 100.0,
    total_collateral_eth: 200.0,
    repay_amount_sum_eth: 50.0,
    borrow_amount_sum_eth: 60.0,
    borrow_count: 3,
    liquidation_count: 0,
    risk_factor: 0.3,
    avg_risk_factor: 0.25,
    market_natr: 0.02,
    market_ht_trendmode: 1.0,
    borrow_timestamp: 1737590400,
    last_tx_timestamp: 1737590400
};

export function WalletForm({ onSubmit, isLoading }) {
    const [mode, setMode] = useState('form'); // 'form' | 'json' | 'address'
    const [formData, setFormData] = useState(INITIAL_STATE);
    const [jsonInput, setJsonInput] = useState(JSON.stringify(INITIAL_STATE, null, 2));
    const [addressInput, setAddressInput] = useState('');
    const [jsonError, setJsonError] = useState(null);

    // Sync JSON input when form data changes (only if in form mode)
    useEffect(() => {
        if (mode === 'form') {
            setJsonInput(JSON.stringify(formData, null, 2));
        }
    }, [formData, mode]);

    const handleModeToggle = (newMode) => {
        if (mode === 'json' && newMode !== 'json') {
            // Validate before switching back
            try {
                const parsed = JSON.parse(jsonInput);
                setFormData(parsed);
                setJsonError(null);
                setMode(newMode);
            } catch (e) {
                setJsonError("Invalid JSON: " + e.message);
            }
        } else {
            setMode(newMode);
        }
    };

    const handleJsonChange = (e) => {
        setJsonInput(e.target.value);
        setJsonError(null);
    };

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: parseFloat(value) || 0 }));
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        if (mode === 'address') {
            if (!addressInput.match(/^0x[a-fA-F0-9]{40}$/)) {
                setJsonError("Invalid Ethereum address format");
                return;
            }
            onSubmit({ address: addressInput });
        } else if (mode === 'json') {
            try {
                const parsed = JSON.parse(jsonInput);
                onSubmit(parsed);
                setJsonError(null);
            } catch (e) {
                setJsonError("Cannot submit: Invalid JSON format");
            }
        } else {
            onSubmit(formData);
        }
    };

    return (
        <Card>
            <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Wallet Features</CardTitle>
                <div className="flex items-center space-x-2">
                    <button
                        type="button"
                        onClick={() => handleModeToggle('form')}
                        className={`p-2 rounded-md transition-colors ${mode === 'form' ? 'bg-primary/10 text-primary' : 'text-gray-400 hover:text-white'}`}
                        title="Form View"
                    >
                        <LayoutGrid size={20} />
                    </button>
                    <button
                        type="button"
                        onClick={() => handleModeToggle('json')}
                        className={`p-2 rounded-md transition-colors ${mode === 'json' ? 'bg-primary/10 text-primary' : 'text-gray-400 hover:text-white'}`}
                        title="JSON Input"
                    >
                        <FileJson size={20} />
                    </button>
                    <button
                        type="button"
                        onClick={() => handleModeToggle('address')}
                        className={`p-2 rounded-md transition-colors ${mode === 'address' ? 'bg-primary/10 text-primary' : 'text-gray-400 hover:text-white'}`}
                        title="Wallet Address"
                    >
                        <Wallet size={20} />
                    </button>
                </div>
            </CardHeader>
            <CardContent>
                <form onSubmit={handleSubmit} className="space-y-6">
                    {mode === 'json' ? (
                        <div className="space-y-4">
                            <div className="relative">
                                <textarea
                                    value={jsonInput}
                                    onChange={handleJsonChange}
                                    className="w-full h-[600px] bg-black/20 border border-white/10 rounded-lg p-4 font-mono text-sm text-gray-300 focus:border-primary/50 focus:ring-1 focus:ring-primary/50 outline-none resize-none"
                                    spellCheck="false"
                                />
                                {jsonError && (
                                    <div className="absolute bottom-4 left-4 right-4 bg-red-500/10 border border-red-500/50 text-red-500 px-4 py-2 rounded-md text-sm">
                                        {jsonError}
                                    </div>
                                )}
                            </div>
                        </div>

                    ) : mode === 'address' ? (
                        <div className="space-y-4">
                            <div className="relative">
                                <label className="block text-sm font-medium text-gray-400 mb-2">Ethereum Wallet Address</label>
                                <input
                                    type="text"
                                    value={addressInput}
                                    onChange={(e) => {
                                        setAddressInput(e.target.value);
                                        setJsonError(null);
                                    }}
                                    placeholder="0x..."
                                    className="w-full bg-black/20 border border-white/10 rounded-lg p-4 font-mono text-sm text-gray-300 focus:border-primary/50 focus:ring-1 focus:ring-primary/50 outline-none"
                                />
                                {jsonError && (
                                    <div className="mt-2 text-red-500 text-sm">
                                        {jsonError}
                                    </div>
                                )}
                                <p className="mt-4 text-xs text-gray-500">
                                    Metrics will be automatically fetched from on-chain data (Etherscan & Aave V3).
                                </p>
                            </div>
                        </div>
                    ) : (
                        <>
                            <div className="space-y-4">
                                <h4 className="text-sm font-medium text-primary border-b border-primary/20 pb-1">Activity Metrics</h4>
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    <Input label="Incoming Txs" name="incoming_tx_count" type="number" value={formData.incoming_tx_count} onChange={handleChange} />
                                    <Input label="Outgoing Txs" name="outgoing_tx_count" type="number" value={formData.outgoing_tx_count} onChange={handleChange} />
                                    <Input label="Wallet Age (s)" name="wallet_age" type="number" value={formData.wallet_age} onChange={handleChange} />
                                    <Input label="Risky Txs" name="risky_tx_count" type="number" value={formData.risky_tx_count} onChange={handleChange} />
                                    <Input label="Last Tx Time" name="last_tx_timestamp" type="number" value={formData.last_tx_timestamp} onChange={handleChange} />
                                </div>
                            </div>

                            <div className="space-y-4">
                                <h4 className="text-sm font-medium text-primary border-b border-primary/20 pb-1">Financials (ETH)</h4>
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    <Input label="Current Balance" name="total_balance_eth" type="number" step="0.01" value={formData.total_balance_eth} onChange={handleChange} />
                                    <Input label="Max Ever" name="max_eth_ever" type="number" step="0.01" value={formData.max_eth_ever} onChange={handleChange} />
                                    <Input label="Min Ever" name="min_eth_ever" type="number" step="0.01" value={formData.min_eth_ever} onChange={handleChange} />
                                    <Input label="Total In" name="incoming_tx_sum_eth" type="number" step="0.01" value={formData.incoming_tx_sum_eth} onChange={handleChange} />
                                    <Input label="Total Out" name="outgoing_tx_sum_eth" type="number" step="0.01" value={formData.outgoing_tx_sum_eth} onChange={handleChange} />
                                    <Input label="Avg Out" name="outgoing_tx_avg_eth" type="number" step="0.01" value={formData.outgoing_tx_avg_eth} onChange={handleChange} />
                                    <Input label="Gas Paid" name="total_gas_paid_eth" type="number" step="0.001" value={formData.total_gas_paid_eth} onChange={handleChange} />
                                </div>
                            </div>

                            <div className="space-y-4">
                                <h4 className="text-sm font-medium text-primary border-b border-primary/20 pb-1">Lending & Risk</h4>
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    <Input label="Borrow Count" name="borrow_count" type="number" value={formData.borrow_count} onChange={handleChange} />
                                    <Input label="Total Borrowed" name="borrow_amount_sum_eth" type="number" step="0.01" value={formData.borrow_amount_sum_eth} onChange={handleChange} />
                                    <Input label="Total Repaid" name="repay_amount_sum_eth" type="number" step="0.01" value={formData.repay_amount_sum_eth} onChange={handleChange} />
                                    <Input label="Liquidations" name="liquidation_count" type="number" value={formData.liquidation_count} onChange={handleChange} />
                                    <Input label="Risk Factor" name="risk_factor" type="number" step="0.01" value={formData.risk_factor} onChange={handleChange} />
                                </div>
                            </div>
                        </>
                    )}

                    <div className="flex justify-end pt-4">
                        <Button type="submit" size="lg" isLoading={isLoading} className="w-full md:w-auto">
                            <Play className="w-4 h-4 mr-2" />
                            {mode === 'json' ? 'Analyze JSON Data' : mode === 'address' ? 'Fetch & Analyze Wallet' : 'Analyze Wallet Reliability'}
                        </Button>
                    </div>
                </form>
            </CardContent>
        </Card >
    );
}
