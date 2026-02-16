import { useQuery } from '@tanstack/react-query';
import { getStats } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/common/Card';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, PieChart, Pie, Cell } from 'recharts';
import { Loader2 } from 'lucide-react';

const COLORS = ['#10B981', '#F43F5E']; // Safe (Emerald), Risky (Rose)

export default function Monitor() {
    const { data: stats, isLoading } = useQuery({ queryKey: ['stats'], queryFn: getStats });

    if (isLoading) {
        return <div className="h-64 flex items-center justify-center text-primary"><Loader2 className="w-8 h-8 animate-spin" /></div>;
    }

    // Derived data for charts
    const pieData = stats ? [
        { name: 'Safe', value: stats.total_predictions - stats.risky_predictions },
        { name: 'Risky', value: stats.risky_predictions },
    ] : [];

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold text-text-primary">System Monitoring</h2>
                <div className="bg-surfaceHighlight/30 px-3 py-1 rounded-md text-xs text-text-secondary border border-slate-700">
                    Last Updated: {new Date().toLocaleTimeString()}
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card className="min-h-[400px] flex flex-col">
                    <CardHeader>
                        <CardTitle>Risk Trend (Last 7 Days)</CardTitle>
                    </CardHeader>
                    <CardContent className="flex-1 min-h-[300px]">
                        {stats?.recent_trend ? (
                            <ResponsiveContainer width="100%" height="100%">
                                <AreaChart data={stats.recent_trend}>
                                    <defs>
                                        <linearGradient id="colorRisk" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="5%" stopColor="#F59E0B" stopOpacity={0.8} />
                                            <stop offset="95%" stopColor="#F59E0B" stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                                    <XAxis dataKey="date" stroke="#94A3B8" fontSize={12} tickLine={false} />
                                    <YAxis stroke="#94A3B8" fontSize={12} tickLine={false} />
                                    <Tooltip
                                        contentStyle={{ backgroundColor: '#1E293B', borderColor: '#334155', color: '#F8FAFC' }}
                                        itemStyle={{ color: '#F8FAFC' }}
                                    />
                                    <Area type="monotone" dataKey="risk_avg" stroke="#F59E0B" fillOpacity={1} fill="url(#colorRisk)" name="Avg Risk Score" />
                                </AreaChart>
                            </ResponsiveContainer>
                        ) : (
                            <div className="h-full flex items-center justify-center text-text-muted">No trend data available</div>
                        )}
                    </CardContent>
                </Card>

                <Card className="min-h-[400px] flex flex-col">
                    <CardHeader>
                        <CardTitle>Risk Distribution</CardTitle>
                    </CardHeader>
                    <CardContent className="flex-1 min-h-[300px] flex items-center justify-center relative">
                        <ResponsiveContainer width="100%" height="100%">
                            <PieChart>
                                <Pie
                                    data={pieData}
                                    cx="50%"
                                    cy="50%"
                                    innerRadius={80}
                                    outerRadius={120}
                                    paddingAngle={5}
                                    dataKey="value"
                                >
                                    {pieData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} stroke="none" />
                                    ))}
                                </Pie>
                                <Tooltip
                                    contentStyle={{ backgroundColor: '#1E293B', borderColor: '#334155', color: '#F8FAFC' }}
                                />
                            </PieChart>
                        </ResponsiveContainer>
                        {/* Center Stats */}
                        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                            <span className="text-3xl font-bold text-text-primary">{stats?.total_predictions}</span>
                            <span className="text-xs text-text-muted">Total Processed</span>
                        </div>
                    </CardContent>
                </Card>
            </div>
        </div>
    );
}
