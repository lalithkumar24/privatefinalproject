import { forwardRef } from 'react';
import { cn } from '../../lib/utils';

export const Input = forwardRef(({ className, label, error, ...props }, ref) => {
    return (
        <div className="space-y-1.5">
            {label && (
                <label className="text-sm font-medium text-text-secondary">
                    {label}
                </label>
            )}
            <input
                className={cn(
                    "flex h-10 w-full rounded-lg border border-slate-700 bg-surface/50 px-3 py-2 text-sm text-text-primary placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-transparent transition-all disabled:opacity-50",
                    error && "border-risky focus:ring-risky/50",
                    className
                )}
                ref={ref}
                {...props}
            />
            {error && (
                <p className="text-xs text-risky">{error}</p>
            )}
        </div>
    );
});

Input.displayName = "Input";
