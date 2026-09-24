import React, { useState, useEffect } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { authService } from '../services/authService';
import { 
  Building2, Lock, Mail, User as UserIcon, Eye, EyeOff,
  Sparkles, CheckCircle2, ShoppingBag, ShieldCheck, ArrowRight,
  KeyRound, RefreshCw, AlertCircle, Check
} from 'lucide-react';

export const AuthLandingPage: React.FC = () => {
  const { setCurrentUser } = useBuilderData();
  const [isSignUp, setIsSignUp] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // OTP Verification State (Signup Only)
  const [otpStep, setOtpStep] = useState(false);
  const [otp, setOtp] = useState('');
  const [devOtpHint, setDevOtpHint] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);
  const [expiresIn, setExpiresIn] = useState(300);

  // Cooldown countdown
  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => {
      setCooldown(prev => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [cooldown]);

  // Expiry countdown
  useEffect(() => {
    if (!otpStep || expiresIn <= 0) return;
    const timer = setInterval(() => {
      setExpiresIn(prev => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [otpStep, expiresIn]);

  const handleSendOtp = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setError('');
    setSuccessMsg('');

    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail) {
      setError('Please enter your email address');
      return;
    }
    if (!fullName.trim()) {
      setError('Please enter your full name');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }
    if (password.length < 6) {
      setError('Password must be at least 6 characters long');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.sendSignupOtp(cleanEmail, fullName);
      setOtpStep(true);
      setCooldown(res.cooldown || 60);
      setExpiresIn(res.expires_in || 300);
      if (res.dev_otp) {
        setDevOtpHint(res.dev_otp);
      }
      setSuccessMsg(`A 6-digit verification code was sent to ${cleanEmail}`);
    } catch (err: any) {
      setError(err.message || 'Failed to send verification code. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleResendOtp = async () => {
    if (cooldown > 0 || loading) return;
    setError('');
    setSuccessMsg('');
    setLoading(true);
    try {
      const res = await authService.sendSignupOtp(email.trim().toLowerCase(), fullName);
      setCooldown(res.cooldown || 60);
      setExpiresIn(res.expires_in || 300);
      if (res.dev_otp) {
        setDevOtpHint(res.dev_otp);
      }
      setSuccessMsg('New verification code sent successfully!');
    } catch (err: any) {
      setError(err.message || 'Failed to resend code');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');

    if (otp.trim().length !== 6) {
      setError('Please enter the full 6-digit verification code');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.verifySignupOtp(
        email.trim().toLowerCase(),
        otp.trim(),
        password,
        fullName
      );
      if (res.user) {
        setCurrentUser(res.user);
      }
    } catch (err: any) {
      setError(err.message || 'OTP verification failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');

    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail) {
      setError('Please enter your email address');
      return;
    }
    if (!password) {
      setError('Please enter your password');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.signIn(cleanEmail, password);
      if (res.user) {
        setCurrentUser(res.user);
      }
    } catch (err: any) {
      setError(err.message || 'Invalid email or password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between relative overflow-hidden font-sans">
      {/* Background Glows */}
      <div className="absolute -top-40 -left-40 w-96 h-96 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-orange-500/10 rounded-full blur-3xl pointer-events-none" />

      {/* Top Header */}
      <header className="h-20 border-b border-slate-800/80 px-6 sm:px-12 flex items-center justify-between z-10 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-amber-500 text-slate-950 font-bold shadow-lg shadow-amber-500/20">
            <Building2 className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-black text-white tracking-tight flex items-center gap-2">
              <span>BuildSmart</span>
              <span className="text-amber-400">AI</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono font-bold">PRO</span>
            </h1>
            <p className="text-[11px] text-slate-400">Construction Management & Real-Estate Platform</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => { setIsSignUp(false); setOtpStep(false); setError(''); setSuccessMsg(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition ${!isSignUp ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Sign In
          </button>
          <button
            onClick={() => { setIsSignUp(true); setOtpStep(false); setError(''); setSuccessMsg(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition ${isSignUp ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-amber-400 hover:bg-slate-700'}`}
          >
            Sign Up Free
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl mx-auto px-6 py-10 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center z-10">
        {/* Left Hero */}
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-300 text-xs font-bold">
            <Sparkles className="h-3.5 w-3.5" /> Built for Indian Real Estate Builders & Contractors
          </div>

          <h2 className="text-3xl sm:text-4xl lg:text-5xl font-black text-white tracking-tight leading-tight">
            Connect what you <span className="text-amber-400">PLAN</span> with what happens on the <span className="text-orange-400">SITE</span>.
          </h2>

          <p className="text-sm text-slate-300 max-w-xl leading-relaxed">
            All-in-one multi-tenant construction management, flat inventory matrix, customer sales agreements, RERA milestones, site labour, material stock, and document archives.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 text-xs">
            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-1">
              <Building2 className="h-4 w-4 text-blue-400" />
              <div className="font-bold text-white">Towers & Units</div>
              <div className="text-slate-400 text-[11px]">Bulk generate 1/2/3 BHK flats with carpet areas and base prices.</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-1">
              <ShoppingBag className="h-4 w-4 text-amber-400" />
              <div className="font-bold text-white">Sales & CRM</div>
              <div className="text-slate-400 text-[11px]">Bookings, token deposits, and UPI/Bank/Cheque ledger.</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-1">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <div className="font-bold text-white">Documents & Safety</div>
              <div className="text-slate-400 text-[11px]">Architectural CAD plans, RERA approvals, and site logs.</div>
            </div>
          </div>
        </div>

        {/* Right Auth Card */}
        <div className="lg:col-span-5 w-full">
          <div className="rounded-3xl border border-slate-800 bg-slate-900/90 shadow-2xl p-8 backdrop-blur-xl space-y-6">
            <div>
              <h3 className="text-xl font-bold text-white">
                {isSignUp 
                  ? (otpStep ? 'Verify Your Corporate Email' : 'Create New Builder Account') 
                  : 'Sign In to Your Workspace'}
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                {isSignUp 
                  ? (otpStep 
                      ? `We sent a 6-digit confirmation OTP code to ${email}`
                      : 'Set up your new company profile and manage your own construction projects')
                  : 'Welcome back! Enter your email and password to resume your workspace'}
              </p>
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-400 flex items-start gap-2">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            {successMsg && (
              <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-400 flex items-start gap-2">
                <Check className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{successMsg}</span>
              </div>
            )}

            {/* OTP Verification View (Signup Only Step 2) */}
            {isSignUp && otpStep ? (
              <form onSubmit={handleVerifyOtp} className="space-y-4 text-xs">
                {devOtpHint && (
                  <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-300 flex items-center justify-between">
                    <div>
                      <span className="font-semibold">Demo Sandbox OTP: </span>
                      <span className="font-mono font-bold tracking-widest text-amber-200">{devOtpHint}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setOtp(devOtpHint)}
                      className="px-2 py-1 bg-amber-500/20 hover:bg-amber-500/30 rounded text-[11px] font-bold text-amber-200"
                    >
                      Fill Code
                    </button>
                  </div>
                )}

                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Enter 6-Digit Email OTP *</label>
                  <div className="relative">
                    <KeyRound className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <input
                      type="text"
                      maxLength={6}
                      required
                      autoFocus
                      placeholder="e.g. 849201"
                      value={otp}
                      onChange={e => setOtp(e.target.value.replace(/\D/g, ''))}
                      className="w-full pl-9 pr-3 py-3 rounded-xl bg-slate-950 border border-slate-800 text-amber-400 font-mono text-center tracking-[0.4em] text-lg font-bold placeholder-slate-600 focus:border-amber-500 focus:outline-none"
                    />
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-slate-400 mt-2">
                    <span>Expires in: <strong className="text-slate-200">{Math.floor(expiresIn / 60)}:{(expiresIn % 60).toString().padStart(2, '0')}</strong></span>
                    <button
                      type="button"
                      disabled={cooldown > 0 || loading}
                      onClick={handleResendOtp}
                      className="text-amber-400 hover:underline disabled:text-slate-600 flex items-center gap-1 font-semibold"
                    >
                      <RefreshCw className={`h-3 w-3 ${loading ? 'animate-spin' : ''}`} />
                      {cooldown > 0 ? `Resend in ${cooldown}s` : 'Resend OTP'}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loading || otp.trim().length !== 6}
                  className="w-full py-3 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center justify-center gap-2 shadow-lg shadow-amber-500/20 disabled:opacity-50 text-xs mt-2"
                >
                  <span>{loading ? 'Verifying OTP...' : 'Verify OTP & Activate Workspace →'}</span>
                </button>

                <div className="text-center pt-2">
                  <button
                    type="button"
                    onClick={() => { setOtpStep(false); setError(''); }}
                    className="text-xs text-slate-400 hover:text-slate-200"
                  >
                    ← Edit signup information
                  </button>
                </div>
              </form>
            ) : (
              /* Signup Step 1 or Sign In */
              <form onSubmit={isSignUp ? handleSendOtp : handleSignIn} className="space-y-4 text-xs">
                {isSignUp && (
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                    <div className="relative">
                      <UserIcon className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                      <input
                        type="text"
                        required
                        placeholder="e.g. Rajesh Singhania"
                        value={fullName}
                        onChange={e => setFullName(e.target.value)}
                        className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none text-xs"
                      />
                    </div>
                  </div>
                )}

                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Corporate Email Address *</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <input
                      type="email"
                      required
                      placeholder="builder@yourcompany.com"
                      value={email}
                      onChange={e => setEmail(e.target.value)}
                      className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none text-xs"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Password *</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      placeholder="••••••••"
                      value={password}
                      onChange={e => setPassword(e.target.value)}
                      className="w-full pl-9 pr-10 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none text-xs"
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

                {isSignUp && (
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Confirm Password *</label>
                    <div className="relative">
                      <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                      <input
                        type="password"
                        required
                        placeholder="••••••••"
                        value={confirmPassword}
                        onChange={e => setConfirmPassword(e.target.value)}
                        className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-slate-100 focus:border-amber-500 focus:outline-none text-xs"
                      />
                    </div>
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-3 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 active:scale-95 transition flex items-center justify-center gap-2 shadow-lg shadow-amber-500/20 disabled:opacity-50 text-xs mt-2"
                >
                  <span>{loading ? 'Processing...' : (isSignUp ? 'Send 6-Digit Verification OTP →' : 'Sign In to Workspace →')}</span>
                </button>
              </form>
            )}

            <div className="text-center pt-2 border-t border-slate-800">
              <button
                onClick={() => { setIsSignUp(!isSignUp); setOtpStep(false); setError(''); setSuccessMsg(''); }}
                className="text-xs text-amber-400 hover:underline font-semibold"
              >
                {isSignUp ? 'Already registered? Click here to Sign In' : "New builder? Click here to Sign Up Free"}
              </button>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-4 text-center text-xs text-slate-500">
        BuildSmart AI • Multi-Tenant Real-Estate SaaS Platform
      </footer>
    </div>
  );
};
