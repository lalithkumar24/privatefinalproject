
import { ShieldCheck, ToggleLeft, ToggleRight, LogOut, User } from 'lucide-react';
import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { setDemoMode, getDemoMode } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { Link, useNavigate } from 'react-router-dom';

export default function Header() {
    const [isDemo, setIsDemo] = useState(getDemoMode());
    const queryClient = useQueryClient();
    const { currentUser, logout } = useAuth();
    const navigate = useNavigate();

    const toggleDemo = () => {
        const newState = !isDemo;
        setDemoMode(newState);
        setIsDemo(newState);
        // Invalidate all queries to force refetch with new mode
        queryClient.invalidateQueries();
    };

    const handleLogout = async () => {
        try {
            await logout();
            navigate('/login');
        } catch {
            console.error("Failed to log out");
        }
    };

    return (
        <header className="h-16 bg-surface/50 backdrop-blur-md border-b border-slate-700/50 px-6 flex items-center justify-between sticky top-0 z-10 w-full shrink-0">
            <div className="flex items-center gap-4">
                {/* System Status */}
                <div className="flex items-center gap-2">
                    <span className="text-text-secondary text-sm">System Status:</span>
                    <span className="flex items-center gap-1 text-xs font-medium bg-emerald-500/10 text-emerald-400 px-2 py-1 rounded-full border border-emerald-500/20">
                        <ShieldCheck className="w-3 h-3" />
                        ONLINE
                    </span>
                </div>

                {/* Demo Toggle */}
                <button
                    onClick={toggleDemo}
                    className="flex items-center gap-2 text-xs font-medium text-text-muted hover:text-text-primary transition-colors"
                >
                    {isDemo ? <ToggleRight className="w-4 h-4 text-primary" /> : <ToggleLeft className="w-4 h-4" />}
                    Demo Mode: {isDemo ? 'ON' : 'OFF'}
                </button>
            </div>

            <div className="flex items-center gap-4">
                <button className="text-sm text-text-muted hover:text-text-primary transition-colors">
                    Documentation
                </button>

                {currentUser ? (
                    <div className="flex items-center gap-3">
                        <span className="text-sm text-text-secondary">{currentUser.email}</span>
                        <button
                            onClick={handleLogout}
                            className="flex items-center gap-1 text-sm text-red-400 hover:text-red-300 transition-colors"
                        >
                            <LogOut className="w-4 h-4" />
                            Logout
                        </button>
                        <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-cyber-blue to-cyber-purple flex items-center justify-center text-xs font-bold text-white">
                            <User className="w-4 h-4" />
                        </div>
                    </div>
                ) : (
                    <div className="flex items-center gap-3">
                        <Link to="/login" className="text-sm text-primary hover:text-primary-hover transition-colors">Login</Link>
                        <Link to="/register" className="text-sm text-text-secondary hover:text-white transition-colors">Register</Link>
                    </div>
                )}
            </div>
        </header>
    );
}
