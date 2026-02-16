import { useQuery } from '@tanstack/react-query';
import { checkHealth, getModelInfo, getStats } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/common/Card';
import { Activity, Server, Database, TrendingUp, AlertTriangle } from 'lucide-react';
import { motion } from 'framer-motion';

export default function Home() {
    const { data: health } = useQuery({ queryKey: ['health'], queryFn: checkHealth });
    const { data: models } = useQuery({ queryKey: ['models'], queryFn: getModelInfo });
    const { data: stats } = useQuery({ queryKey: ['stats'], queryFn: getStats });

    const container = {
        hidden: { opacity: 0 },
        show: {
            opacity: 1,
            transition: {
                staggerChildren: 0.1
            }
        }
    };

    const item = {
        hidden: { y: 20, opacity: 0 },
        show: { y: 0, opacity: 1 }
    };

    return (
        <motion.div
            variants={container}
            initial="hidden"
            animate="show"
            className="space-y-6"
        >
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <StatsCard
                    title="System Status"
                    value={health?.status === 'healthy' ? 'Operational' : 'Issues'}
                    icon={Server}
                    status={health?.status === 'healthy' ? 'success' : 'error'}
                    subtext={`Version: ${health?.version || '--'}`}
                />
                <StatsCard
                    title="Active Models"
                    value={models?.base_models?.length || 0}
                    icon={Database}
                    subtext={models?.ensemble_type || 'Unknown'}
                />
                <StatsCard
                    title="Total Predictions"
                    value={stats?.total_predictions || 0}
                    icon={Activity}
                    subtext="Lifetime processed"
                />
                <StatsCard
                    title="Risky Volume"
                    value={stats?.risky_predictions || 0}
                    icon={AlertTriangle}
                    status="warning"
                    subtext="Risky wallets identified"
                />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
                <Card className="md:col-span-8">
                    <CardHeader>
                        <CardTitle>Model Performance</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="h-[300px] flex items-center justify-center text-text-muted">
                            {/* Placeholder for chart */}
                            Chart Visualization (Coming in Monitor Page)
                        </div>
                    </CardContent>
                </Card>

                <Card className="md:col-span-4">
                    <CardHeader>
                        <CardTitle>Risk Distribution</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-4">
                            <DistributionItem label="Safe" percentage={85} color="bg-emerald-500" />
                            <DistributionItem label="Medium" percentage={10} color="bg-amber-500" />
                            <DistributionItem label="High" percentage={5} color="bg-rose-500" />
                        </div>
                    </CardContent>
                </Card>
            </div>
        </motion.div>
    );
}

function StatsCard({ title, value, icon: Icon, subtext, status = 'default' }) {
    const statusColors = {
        default: "text-primary",
        success: "text-emerald-400",
        warning: "text-amber-400",
        error: "text-rose-400",
    };

    return (
        <Card>
            <CardContent className="p-6">
                <div className="flex items-center justify-between">
                    <div>
                        <p className="text-sm font-medium text-text-secondary">{title}</p>
                        <h4 className={`text-2xl font-bold mt-2 ${statusColors[status]}`}>{value}</h4>
                    </div>
                    <div className="p-3 bg-surfaceHighlight rounded-lg">
                        <Icon className="w-5 h-5 text-text-muted" />
                    </div>
                </div>
                {subtext && <p className="text-xs text-text-muted mt-2">{subtext}</p>}
            </CardContent>
        </Card>
    );
}

function DistributionItem({ label, percentage, color }) {
    return (
        <div>
            <div className="flex justify-between text-sm mb-1">
                <span className="text-text-secondary">{label}</span>
                <span className="text-text-primary">{percentage}%</span>
            </div>
            <div className="h-2 bg-surfaceHighlight rounded-full overflow-hidden">
                <div className={`h-full ${color}`} style={{ width: `${percentage}%` }} />
            </div>
        </div>
    );
}
