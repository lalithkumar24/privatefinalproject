/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                background: '#0B1120', // Very dark blue/slate
                surface: '#1E293B',    // Slate 800
                surfaceHighlight: '#334155', // Slate 700
                primary: '#10B981',    // Emerald 500
                secondary: '#64748B',  // Slate 500
                safe: '#10B981',       // Emerald 500
                risky: '#F43F5E',      // Rose 500
                medium: '#F59E0B',     // Amber 500
                text: {
                    primary: '#F8FAFC',  // Slate 50
                    secondary: '#94A3B8', // Slate 400
                    muted: '#64748B',    // Slate 500
                },
                cyber: {
                    blue: '#38BDF8',     // Sky 400
                    purple: '#A78BFA',   // Violet 400
                }
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],
            },
            backgroundImage: {
                'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
                'cyber-gradient': 'linear-gradient(to right, #10B981, #38BDF8)',
            }
        },
    },
    plugins: [],
}
