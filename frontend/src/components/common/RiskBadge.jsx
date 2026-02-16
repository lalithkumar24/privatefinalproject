import { cn } from '../../lib/utils';
import { ShieldCheck, AlertTriangle, ShieldAlert, BadgeCheck } from 'lucide-react';

const riskConfig = {
    safe: {
        color: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
        icon: ShieldCheck,
        label: "Safe"
    },
    medium: {
        color: "text-amber-400 bg-amber-400/10 border-amber-400/20",
        icon: AlertTriangle,
        label: "Medium Risk"
    },
    high: {
        color: "text-rose-400 bg-rose-400/10 border-rose-400/20",
        icon: ShieldAlert,
        label: "High Risk"
    },
    critical: {
        color: "text-red-500 bg-red-500/10 border-red-500/20",
        icon: ShieldAlert,
        label: "Critical"
    },
    unknown: {
        color: "text-slate-400 bg-slate-400/10 border-slate-400/20",
        icon: BadgeCheck,
        label: "Unknown"
    }
};

export function RiskBadge({ level, className }) {
    const config = riskConfig[level?.toLowerCase()] || riskConfig.unknown;
    const Icon = config.icon;

    return (
        <span className={cn(
            "inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border",
            config.color,
            className
        )}>
            <Icon className="w-3.5 h-3.5" />
            {config.label}
        </span>
    );
}
