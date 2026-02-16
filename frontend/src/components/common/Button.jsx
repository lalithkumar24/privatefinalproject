import { cn } from '../../lib/utils';
import { Loader2 } from 'lucide-react';

const variants = {
    primary: "bg-primary hover:bg-primary/90 text-white shadow-lg shadow-primary/20",
    secondary: "bg-surfaceHighlight hover:bg-secondary/20 text-text-primary border border-slate-600",
    outline: "border border-slate-600 text-text-secondary hover:text-text-primary hover:bg-surfaceHighlight",
    ghost: "text-text-secondary hover:text-text-primary hover:bg-surfaceHighlight/50",
    danger: "bg-risky hover:bg-risky/90 text-white shadow-lg shadow-risky/20",
};

const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
    lg: "px-6 py-3 text-base",
};

export function Button({
    className,
    variant = "primary",
    size = "md",
    isLoading,
    disabled,
    children,
    ...props
}) {
    return (
        <button
            className={cn(
                "inline-flex items-center justify-center font-medium transition-all duration-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/50 disabled:opacity-50 disabled:cursor-not-allowed",
                variants[variant],
                sizes[size],
                className
            )}
            disabled={disabled || isLoading}
            {...props}
        >
            {isLoading && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
            {children}
        </button>
    );
}
