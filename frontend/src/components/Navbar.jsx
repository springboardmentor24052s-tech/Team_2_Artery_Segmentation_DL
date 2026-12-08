import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Menu, RotateCcw, User, LogOut, CheckCircle2 } from 'lucide-react';
import DemoBadge from './DemoBadge';
import ThemeToggle from './ThemeToggle';
import { useAuth } from '../context/AuthContext';
import { useCases } from '../context/CaseContext';
import { APP_NAME } from '../utils/constants';

export default function Navbar({ onToggleSidebar }) {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { refreshCases } = useCases();
  const [resetToast, setResetToast] = useState(false);

  const handleReset = async () => {
    const refreshed = await refreshCases();
    setResetToast(refreshed);
    if (refreshed) {
      window.dispatchEvent(new Event('arteryai:refresh-dashboard'));
      setTimeout(() => setResetToast(false), 3000);
    }
  };

  const handleLogout = async () => {
    try {
      await logout();
      navigate('/login', { replace: true });
    } catch (error) {
      navigate('/login', {
        replace: true,
        state: {
          logoutError: error.message || 'The server session could not be revoked.',
        },
      });
    }
  };

  return (
    <header className="sticky top-0 z-30 h-16 bg-white border-b border-slate-200/80 px-4 sm:px-6 flex items-center justify-between shadow-2xs">
      {/* Left: Mobile hamburger + Project branding text */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onToggleSidebar}
          className="lg:hidden p-2 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100 focus:outline-none focus:ring-2 focus:ring-slate-300"
          aria-label="Toggle navigation menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="hidden sm:block">
          <h1 className="text-sm font-semibold text-slate-900 leading-tight">
            Coronary Artery Segmentation &amp; Stenosis Research
          </h1>
          <p className="text-xs text-slate-500">
            ARCADE X-ray Coronary Angiography (XCA) Benchmark Platform
          </p>
        </div>
        <div className="sm:hidden font-semibold text-slate-900 text-sm">
          {APP_NAME}
        </div>
      </div>

      {/* Right: theme, data refresh, and user actions */}
      <div className="flex items-center gap-2 sm:gap-3">
        <ThemeToggle />
        {/* Reset feedback toast notification */}
        {resetToast && (
          <div className="hidden md:flex items-center gap-1.5 text-xs text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-md border border-emerald-200 animate-in fade-in">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
            <span>Cases refreshed</span>
          </div>
        )}

        {/* Refresh Cases button */}
        <button
          type="button"
          onClick={handleReset}
          title="Refresh local cases and dashboard statistics"
          className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium text-slate-600 hover:text-slate-900 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-md transition-colors"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Refresh Cases</span>
        </button>

        {/* Demo Mode Badge */}
        <DemoBadge />

        {/* User Pill / Actions */}
        <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-blue-50 text-blue-700 border border-blue-200 flex items-center justify-center text-xs font-semibold">
            <User className="w-4 h-4 text-blue-600" />
          </div>
          <div className="hidden xl:block text-left">
            <p className="text-xs font-medium text-slate-800 leading-none">
              {user?.name || 'Researcher'}
            </p>
            <p className="text-[10px] text-slate-500 mt-0.5 leading-none">
              Cardiovascular Research
            </p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            title="Sign out"
            aria-label="Sign out"
            className="p-2 rounded-lg text-slate-500 hover:text-rose-700 hover:bg-rose-50 transition-colors"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
