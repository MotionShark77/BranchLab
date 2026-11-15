import React from 'react';
import { useBackend } from '../../context/BackendContext';
import { Badge } from '../common/Badge';
import { Activity, Power, RefreshCw, Radio } from 'lucide-react';

export const Header: React.FC = () => {
  const {
    isBackendOnline,
    status,
    refreshStatus,
    initSimulation,
    disconnect,
    isLoading,
  } = useBackend();

  const isSimulated = status?.is_simulated ?? false;
  const isHardware = status?.mode === 'hardware';
  const isDisconnected = !status || status.mode === 'disconnected';

  return (
    <header className="h-16 bg-surface/80 border-b border-border-subtle px-6 flex items-center justify-between backdrop-blur-md sticky top-0 z-20">
      {/* Operating Mode Status Pill */}
      <div className="flex items-center gap-3">
        <span className="text-xs font-mono text-slate-400">MODE:</span>
        {isHardware ? (
          <Badge variant="emerald" pulse>
            <Radio className="w-3 h-3" />
            HARDWARE (ARDUINO UNO: {status.port})
          </Badge>
        ) : isSimulated ? (
          <Badge variant="amber">
            <Activity className="w-3 h-3" />
            SIMULATION MODE (SOFTWARE MODEL)
          </Badge>
        ) : (
          <Badge variant="slate">
            DISCONNECTED
          </Badge>
        )}

        {status?.is_busy && (
          <Badge variant="indigo" pulse>
            EXPERIMENT RUNNING
          </Badge>
        )}
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-3">
        {/* Quick Connection Controls */}
        {isDisconnected ? (
          <button
            onClick={() => initSimulation()}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-amber-600/20 text-amber-300 border border-amber-500/40 hover:bg-amber-600/30 transition-all"
          >
            <Activity className="w-3.5 h-3.5" />
            Init Simulation Mode
          </button>
        ) : (
          <button
            onClick={() => disconnect()}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-950/40 text-rose-300 border border-rose-800/40 hover:bg-rose-950/70 transition-all"
          >
            <Power className="w-3.5 h-3.5" />
            Disconnect
          </button>
        )}

        {/* Refresh Status */}
        <button
          onClick={() => refreshStatus()}
          title="Refresh server status"
          className="p-2 rounded-lg bg-surface-elevated text-slate-400 hover:text-slate-200 hover:bg-surface-hover border border-border-subtle transition-all"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
        </button>

        {/* Backend Online Indicator */}
        <div className="flex items-center gap-2 pl-3 border-l border-border-subtle text-xs">
          <span
            className={`w-2 h-2 rounded-full ${
              isBackendOnline ? 'bg-emerald-400 shadow-sm shadow-emerald-400' : 'bg-rose-500'
            }`}
          />
          <span className="font-mono text-[11px] text-slate-400">
            {isBackendOnline ? 'API ONLINE' : 'API OFFLINE'}
          </span>
        </div>
      </div>
    </header>
  );
};
