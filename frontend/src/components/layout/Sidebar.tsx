import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Cpu,
  Microchip,
  PlaySquare,
  BarChart3,
  GitBranch,
} from 'lucide-react';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/predictors', label: 'Predictor Comparison', icon: Cpu },
  { to: '/hardware', label: 'Hardware Monitor', icon: Microchip },
  { to: '/runner', label: 'Experiment Runner', icon: PlaySquare },
  { to: '/analytics', label: 'Analytics & Export', icon: BarChart3 },
];

export const Sidebar: React.FC = () => {
  return (
    <aside className="w-64 bg-surface border-r border-border-subtle flex flex-col shrink-0 min-h-screen">
      {/* Brand Header */}
      <div className="h-16 flex items-center gap-3 px-5 border-b border-border-subtle">
        <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-indigo-600 to-sky-500 flex items-center justify-center shadow-lg shadow-indigo-600/30">
          <GitBranch className="w-5 h-5 text-white" />
        </div>
        <div>
          <h1 className="text-sm font-bold text-white tracking-wide">BRANCHLAB</h1>
          <p className="text-[10px] font-mono text-slate-400">HARDWARE-IN-THE-LOOP</p>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 p-3 space-y-1">
        <div className="px-3 py-2 text-[10px] font-mono font-semibold text-slate-500 tracking-wider">
          NAVIGATION
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/40 shadow-sm shadow-indigo-900/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-surface-elevated'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      {/* Footer Info */}
      <div className="p-4 border-t border-border-subtle bg-surface-elevated/40">
        <div className="flex items-center justify-between text-[11px] text-slate-400">
          <span>Firmware</span>
          <span className="font-mono text-slate-300">Phase 6A Opt-A</span>
        </div>
        <div className="flex items-center justify-between text-[11px] text-slate-400 mt-1.5">
          <span>Arduino Pin Bus</span>
          <span className="font-mono text-slate-300">D2–D12</span>
        </div>
        <div className="flex items-center justify-between text-[11px] text-slate-400 mt-1.5">
          <span>Baudrate</span>
          <span className="font-mono text-slate-300">9600 8N1</span>
        </div>
      </div>
    </aside>
  );
};
