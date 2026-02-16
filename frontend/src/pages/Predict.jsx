import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { predictWallet, analyzeWallet } from '../lib/api';
import { WalletForm } from '../components/domain/WalletForm';
import { RiskScorecard } from '../components/domain/RiskScorecard';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle } from 'lucide-react';


import { useAuth } from '../context/AuthContext';

export default function Predict() {
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);
    const { currentUser } = useAuth();

    const mutation = useMutation({
        mutationFn: async (data) => {
            let token = null;
            if (currentUser) {
                token = await currentUser.getIdToken();
            }
            if (data.address) {
                return analyzeWallet({ address: data.address, token });
            }
            return predictWallet({ features: data, token });
        },
        onSuccess: (data) => {
            setResult(data);
            setError(null);
        },
        onError: (err) => {
            console.error(err);
            setError("Prediction failed. Please try again or check API connection.");
        }
    });

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold text-text-primary">Single Wallet Analysis</h2>
                <p className="text-sm text-text-muted">Enter wallet metrics to assess credit risk</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
                <div className="lg:col-span-8">
                    <WalletForm
                        onSubmit={(data) => mutation.mutate(data)}
                        isLoading={mutation.isPending}
                    />

                    {error && (
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className="mt-4 p-4 bg-risky/10 border border-risky/20 rounded-lg flex items-center gap-2 text-risky text-sm"
                        >
                            <AlertTriangle className="w-4 h-4" />
                            {error}
                        </motion.div>
                    )}
                </div>

                <div className="lg:col-span-4 sticky top-24">
                    <AnimatePresence mode="wait">
                        {result ? (
                            <RiskScorecard result={result} key="result" />
                        ) : (
                            <motion.div
                                key="placeholder"
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                                exit={{ opacity: 0 }}
                                className="h-64 border-2 border-dashed border-slate-700 rounded-xl flex items-center justify-center text-text-muted text-sm text-center p-6"
                            >
                                Submit wallet data to view<br />risk assessment score
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>
            </div>
        </div>
    );
}
