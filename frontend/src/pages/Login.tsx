import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { HardHat, Lock, Mail, Sparkles, ArrowRight, Eye, EyeOff, CheckCircle2 } from 'lucide-react';

export const LoginPage: React.FC = () => {
  const { login, switchRoleDemo, loading } = useAuth();
  const [email, setEmail] = useState('builder@buildsmart.ai');
  const [password, setPassword] = useState('builder123');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await login(email.trim(), password.trim());
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid email or password');
    }
  };

  const demoRoles = [
    { role: 'builder', label: 'Builder / Owner', email: 'builder@buildsmart.ai', pass: 'builder123', desc: 'Financial, safety & portfolio oversight', color: 'border-amber-500/50 bg-amber-500/10 text-amber-300' },
    { role: 'pm', label: 'Project Manager', email: 'pm@buildsmart.ai', pass: 'pm123', desc: 'Gantt tasks, materials & contractor tracking', color: 'border-blue-500/50 bg-blue-500/10 text-blue-300' },
    { role: 'site_engineer', label: 'Site Engineer', email: 'engineer@buildsmart.ai', pass: 'engineer123', desc: 'Daily logs, worker check-in & camera feeds', color: 'border-emerald-500/50 bg-emerald-500/10 text-emerald-300' },
    { role: 'contractor', label: 'Contractor', email: 'contractor@buildsmart.ai', pass: 'contractor123', desc: 'Assigned task progress & milestone billing', color: 'border-purple-500/50 bg-purple-500/10 text-purple-300' },
    { role: 'worker', label: 'Worker', email: 'worker@buildsmart.ai', pass: 'worker123', desc: 'Daily task board & attendance profile', color: 'border-cyan-500/50 bg-cyan-500/10 text-cyan-300' },
    { role: 'admin', label: 'System Admin', email: 'admin@buildsmart.ai', pass: 'admin123', desc: 'System settings, users & global control', color: 'border-rose-500/50 bg-rose-500/10 text-rose-300' },
  ];

  const handleFillCredentials = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail);
    setPassword(demoPass);
    setError('');
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-slate-950 relative overflow-hidden">
      {/* Background Glow */}
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-amber-500/10 rounded-full blur-3xl pointer-events-none"></div>
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-orange-500/10 rounded-full blur-3xl pointer-events-none"></div>

      <div className="w-full max-w-4xl grid grid-cols-1 lg:grid-cols-2 rounded-3xl border border-slate-800 bg-slate-900/90 shadow-2xl overflow-hidden z-10 backdrop-blur-xl">
        {/* Left Login Form */}
        <div className="p-8 lg:p-10 space-y-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2.5 mb-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
                <HardHat className="h-6 w-6" />
              </div>
              <h1 className="text-xl font-bold text-white tracking-tight">
                BuildSmart <span className="text-amber-400">AI</span>
              </h1>
            </div>

            <h2 className="text-lg font-bold text-white">Sign In to Platform</h2>
            <p className="text-xs text-slate-400 mt-1">
              AI-Powered Construction Management & Site Monitoring Platform
            </p>

            {error && (
              <div className="mt-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-400">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4 text-xs">
              <div>
                <label className="block text-slate-300 mb-1 font-medium">Email or Username</label>
                <div className="relative">
                  <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                  <input
                    type="text"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="builder@buildsmart.ai or 'builder'"
                    className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 mb-1 font-medium">Password</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="builder123"
                    className="w-full pl-9 pr-10 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center justify-center gap-2 shadow-lg shadow-amber-500/20 disabled:opacity-50"
              >
                <span>{loading ? 'Signing in...' : 'Sign In'}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          </div>

          <div className="text-[11px] text-slate-500 text-center">
            Default credentials: <span className="font-mono text-slate-400">builder@buildsmart.ai / builder123</span>
          </div>
        </div>

        {/* Right 1-Click Role Switcher Demo Panel */}
        <div className="p-8 lg:p-10 bg-slate-950 border-t lg:border-t-0 lg:border-l border-slate-800 space-y-4 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-amber-400 text-xs font-bold uppercase tracking-wider mb-1">
              <Sparkles className="h-4 w-4" /> 1-Click Instant Demo Login
            </div>
            <p className="text-[11px] text-slate-400 mb-3">
              Click any persona below to immediately enter the dashboard with full pre-loaded site data:
            </p>

            <div className="space-y-2">
              {demoRoles.map(item => (
                <div
                  key={item.role}
                  className={`p-2.5 rounded-xl border transition flex items-center justify-between ${item.color}`}
                >
                  <div 
                    onClick={() => handleFillCredentials(item.email, item.pass)}
                    className="cursor-pointer flex-1 mr-2"
                  >
                    <div className="font-bold text-xs text-slate-100 flex items-center gap-1.5">
                      {item.label}
                      <span className="text-[10px] font-mono text-slate-400 font-normal">({item.pass})</span>
                    </div>
                    <div className="text-[10px] text-slate-400 truncate">{item.email}</div>
                  </div>
                  <button
                    onClick={async () => {
                    setError('');
                    try {
                      await switchRoleDemo(item.role);
                    } catch (err: any) {
                      setError(err.response?.data?.detail || 'Login failed');
                    }
                  }}
                    className="px-2.5 py-1 rounded-lg bg-amber-500 text-slate-950 text-[10px] font-bold hover:brightness-110 transition flex items-center gap-1 shrink-0"
                  >
                    <span>Enter</span>
                    <ArrowRight className="h-3 w-3" />
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="text-[10px] text-slate-500 border-t border-slate-900 pt-2 text-center">
            BuildSmart AI Platform • All roles pre-configured and authenticated
          </div>
        </div>
      </div>
    </div>
  );
};
