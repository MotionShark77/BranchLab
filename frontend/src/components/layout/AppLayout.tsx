import React from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { useBackend } from '../../context/BackendContext';
import { AlertCircle } from 'lucide-react';

export const AppLayout: React.FC = () => {
  const { isBackendOnline, status } = useBackend();

  return (
    <div className="flex min-h-screen bg-background text-slate-100">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header />

        {/* Telemetry provenance notification banner */}
        {status?.telemetry_notice && (
          <div
            className={`px-6 py-2 border-b text-xs font-mono flex items-center gap-2 ${
              status.is_simulated
                ? 'bg-amber-950/20 border-amber-900/40 text-amber-300'
                : status.mode === 'hardware'
                ? 'bg-emerald-950/20 border-emerald-900/40 text-emerald-300'
                : 'bg-slate-900/50 border-slate-800 text-slate-400'
            }`}
          >
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            <span className="truncate">{status.telemetry_notice}</span>
          </div>
        )}

        {/* Offline Banner if backend unreachable */}
        {!isBackendOnline && (
          <div className="bg-rose-950/50 border-b border-rose-900 px-6 py-3 text-rose-300 text-xs font-medium flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-rose-400" />
              <span>
                Backend server at <strong>127.0.0.1:8000</strong> is currently unreachable. Make sure the FastAPI service is running.
              </span>
            </div>
            <code className="bg-rose-900/40 px-2 py-0.5 rounded text-[11px] font-mono">
              ./.venv/bin/uvicorn server.app:app --host 127.0.0.1 --port 8000
            </code>
          </div>
        )}

        <main className="flex-1 p-6 overflow-y-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
