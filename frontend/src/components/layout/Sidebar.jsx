import { Link, useLocation } from 'react-router-dom';
import { LayoutDashboard, Wallet, Layers, Activity } from 'lucide-react';
import { cn } from '../../lib/utils';
import { motion } from 'framer-motion';

const navItems = [
    { icon: LayoutDashboard, label: 'Overview', path: '/' },
    { icon: Wallet, label: 'Single Analysis', path: '/predict' },
    { icon: Layers, label: 'Batch Processing', path: '/batch' },
    { icon: Activity, label: 'Monitoring', path: '/monitor' },
];

export default function Sidebar() {
    const location = useLocation();

    return (
        <div className="w-64 bg-surface border-r border-slate-700/50 min-h-screen flex flex-col">
            <div className="p-6">
                <h1 className="text-2xl font-bold bg-clip-text text-transparent bg-cyber-gradient">
                    RiskScanner
                </h1>
                <p className="text-xs text-text-muted mt-1">DeFi Credit Risk Engine</p>
            </div>

            <nav className="flex-1 px-4 py-4 space-y-2">
                {navItems.map((item) => {
                    const isActive = location.pathname === item.path;
                    return (
                        <Link
                            key={item.path}
                            to={item.path}
                            className={cn(
                                "flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all duration-200",
                                isActive
                                    ? "bg-primary/10 text-primary border border-primary/20"
                                    : "text-text-secondary hover:bg-surfaceHighlight hover:text-text-primary"
                            )}
                        >
                            <item.icon className="w-5 h-5" />
                            <span>{item.label}</span>
                            {isActive && (
                                <motion.div
                                    layoutId="activeTab"
                                    className="absolute left-0 w-1 h-8 bg-primary rounded-r-full"
                                />
                            )}
                        </Link>
                    );
                })}
            </nav>

            <div className="p-4 border-t border-slate-700/50">
                <div className="bg-surfaceHighlight/50 rounded-lg p-3 text-xs text-text-muted flex items-center justify-between">
                    <span>Version</span>
                    <span className="font-mono text-primary">v2.0.0</span>
                </div>
            </div>
        </div>
    );
}
