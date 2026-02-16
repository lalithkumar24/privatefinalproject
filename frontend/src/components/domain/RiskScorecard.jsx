import { Card, CardContent } from '../common/Card';
import { RiskBadge } from '../common/RiskBadge';
import { motion } from 'framer-motion';

export function RiskScorecard({ result }) {
    if (!result) return null;

    const { probability, risk_level, confidence, credit_score, max_ltv, recommended_collateral_ratio } = result;

    // Color determination based on risk
    const getRiskColor = (prob) => {
        if (prob < 0.3) return '#10B981'; // Emerald
        if (prob < 0.7) return '#F59E0B'; // Amber
        return '#F43F5E'; // Rose
    };

    const riskColor = getRiskColor(probability);

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5 }}
        >
            <Card className="h-full border-t-4" style={{ borderTopColor: riskColor }}>
                <CardContent className="p-6 flex flex-col items-center text-center space-y-6">

                    <div className="space-y-2">
                        <h3 className="text-lg font-medium text-text-secondary">Risk Assessment</h3>
                        <div className="flex justify-center">
                            <RiskBadge level={risk_level} className="text-sm px-3 py-1" />
                        </div>
                    </div>

                    <div className="relative w-40 h-40 flex items-center justify-center">
                        {/* SVG Gauge */}
                        <svg className="w-full h-full transform -rotate-90">
                            <circle
                                cx="80"
                                cy="80"
                                r="70"
                                stroke="currentColor"
                                strokeWidth="10"
                                fill="transparent"
                                className="text-surfaceHighlight"
                            />
                            <motion.circle
                                cx="80"
                                cy="80"
                                r="70"
                                stroke={riskColor}
                                strokeWidth="10"
                                fill="transparent"
                                strokeDasharray="440"
                                strokeDashoffset={440 - (440 * probability)}
                                strokeLinecap="round"
                                initial={{ strokeDashoffset: 440 }}
                                animate={{ strokeDashoffset: 440 - (440 * probability) }}
                                transition={{ duration: 1.5, ease: "easeOut" }}
                            />
                        </svg>
                        <div className="absolute inset-0 flex flex-col items-center justify-center">
                            <span className="text-3xl font-bold text-text-primary">
                                {(probability * 100).toFixed(1)}%
                            </span>
                            <span className="text-xs text-text-muted">Probability</span>
                        </div>
                    </div>

                    <div className="w-full grid grid-cols-2 gap-4 text-sm">
                        <div className="bg-surfaceHighlight/30 p-3 rounded-lg">
                            <p className="text-text-muted mb-1">Confidence</p>
                            <p className="text-text-primary font-medium">{(confidence * 100).toFixed(1)}%</p>
                        </div>
                        <div className="bg-surfaceHighlight/30 p-3 rounded-lg">
                            <p className="text-text-muted mb-1">Model</p>
                            <p className="text-text-primary font-medium">Ensemble</p>
                        </div>
                    </div>

                    {/* Credit Score Gauge */}
                    <div className="mt-8 pt-6 border-t border-border w-full flex flex-col items-center space-y-4">
                        <div className="space-y-1">
                            <h3 className="text-lg font-medium text-text-secondary">Credit Score</h3>
                            <p className="text-xs text-text-muted">FICO® Score Range: 300 - 850</p>
                        </div>

                        <div className="relative w-40 h-40 flex items-center justify-center">
                            {/* SVG Gauge */}
                            <svg className="w-full h-full transform -rotate-90">
                                <circle
                                    cx="80"
                                    cy="80"
                                    r="70"
                                    stroke="currentColor"
                                    strokeWidth="10"
                                    fill="transparent"
                                    className="text-surfaceHighlight"
                                />
                                <motion.circle
                                    cx="80"
                                    cy="80"
                                    r="70"
                                    stroke={riskColor} // Use same color coding
                                    strokeWidth="10"
                                    fill="transparent"
                                    strokeDasharray="440"
                                    strokeDashoffset={440 - (440 * ((credit_score - 300) / 550))}
                                    strokeLinecap="round"
                                    initial={{ strokeDashoffset: 440 }}
                                    animate={{ strokeDashoffset: 440 - (440 * ((credit_score - 300) / 550)) }}
                                    transition={{ duration: 1.5, ease: "easeOut" }}
                                />
                            </svg>
                            <div className="absolute inset-0 flex flex-col items-center justify-center">
                                <span className="text-3xl font-bold text-text-primary">
                                    {credit_score}
                                </span>
                                <span className="text-sm font-medium" style={{ color: riskColor }}>
                                    {credit_score >= 700 ? 'Excellent' :
                                        credit_score >= 600 ? 'Good' :
                                            credit_score >= 500 ? 'Fair' : 'Poor'}
                                </span>
                            </div>
                        </div>
                    </div>

                    {/* Loan Recommendations */}
                    <div className="w-full mt-4 p-4 bg-background/50 rounded-xl border border-border">
                        <h4 className="text-sm font-medium text-text-secondary mb-3">Loan Recommendations</h4>
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <p className="text-xs text-text-muted mb-1">Max LTV</p>
                                <p className="text-lg font-bold text-text-primary">{(max_ltv * 100).toFixed(0)}%</p>
                            </div>
                            <div>
                                <p className="text-xs text-text-muted mb-1">Rec. Collateral</p>
                                <p className="text-lg font-bold text-text-primary">{(recommended_collateral_ratio * 100).toFixed(0)}%</p>
                            </div>
                        </div>
                    </div>

                </CardContent>
            </Card>
        </motion.div>
    );
}
