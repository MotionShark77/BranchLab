import React from 'react';
import { OperatingMode } from '../../types';

interface FsmStateNodeProps {
  currentBits: string; // e.g. "100"
  isHardware?: boolean;
  mode?: OperatingMode;
}

const STATES = [
  { bits: '000', name: 'Strongly NT', pred: 0, tag: 'NT' },
  { bits: '100', name: 'Weakly NT (RESET)', pred: 0, tag: 'NT' },
  { bits: '110', name: 'Weakly Taken', pred: 1, tag: 'T' },
  { bits: '111', name: 'Strongly Taken', pred: 1, tag: 'T' },
];

export const FsmStateNode: React.FC<FsmStateNodeProps> = ({
  currentBits,
  isHardware = false,
  mode,
}) => {
  const effectiveMode: OperatingMode = mode ?? (isHardware ? 'hardware' : 'simulation');
  const isHw = effectiveMode === 'hardware';
  const isSim = effectiveMode === 'simulation';

  return (
    <div className="bg-surface-elevated border border-border-subtle rounded-xl p-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-200">
            {isHw
              ? 'Physical 3-Bit Saturating FSM'
              : isSim
              ? '3-Bit FSM Reference Model (Simulated)'
              : '3-Bit FSM Reference Architecture'}
          </span>
          {isHw ? (
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-950/80 text-emerald-300 border border-emerald-800 flex items-center gap-1 font-semibold">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              PHYSICAL HARDWARE (74HC ICs)
            </span>
          ) : isSim ? (
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-amber-950/80 text-amber-300 border border-amber-800 flex items-center gap-1 font-semibold">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
              SIMULATED (SoftwareModelClient)
            </span>
          ) : (
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700 flex items-center gap-1 font-semibold">
              <span className="w-1.5 h-1.5 rounded-full bg-slate-500" />
              DISCONNECTED
            </span>
          )}
        </div>
        <span className="font-mono text-xs text-indigo-400 bg-slate-900 px-2 py-0.5 rounded border border-border-subtle">
          State: <strong className="text-slate-100">{currentBits}</strong>
        </span>
      </div>

      <p className="text-[11px] text-slate-400 mb-3">
        {isHw
          ? 'Physical state sampled from 74HC IC flip-flops (t1, t2, t3) via Arduino pins D5–D7. Pin D6 (t2) drives LED D12.'
          : isSim
          ? 'Software emulation via Python reference model (ThreeBitFSM). State transitions mirror hardware logic equations without physical ICs.'
          : 'Reference FSM model. Connect Arduino Uno hardware or initialize simulation to observe live state transitions.'}
      </p>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
        {STATES.map((s) => {
          const isActive = currentBits === s.bits;
          return (
            <div
              key={s.bits}
              className={`p-3 rounded-lg border text-center transition-all ${
                isActive
                  ? isHw
                    ? 'bg-emerald-950/40 border-emerald-500 shadow-md shadow-emerald-500/20 ring-1 ring-emerald-400/60'
                    : isSim
                    ? 'bg-indigo-950/70 border-indigo-500 shadow-md shadow-indigo-500/20 ring-1 ring-indigo-400/50'
                    : 'bg-slate-800/60 border-slate-600 shadow-sm ring-1 ring-slate-500/40'
                  : 'bg-surface border-border-subtle/70 opacity-60'
              }`}
            >
              <div className="flex items-center justify-center gap-1.5 mb-1">
                <span className="font-mono text-sm font-bold tracking-wider text-slate-100">
                  {s.bits}
                </span>
                <span
                  className={`text-[9px] font-mono px-1 rounded font-semibold ${
                    s.pred === 1
                      ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                      : 'bg-rose-950 text-rose-400 border border-rose-800'
                  }`}
                >
                  {s.tag}
                </span>
              </div>
              <p className="text-[11px] text-slate-300 font-medium truncate">{s.name}</p>
              <p className="text-[9px] font-mono text-slate-500 mt-1">
                t2 = {s.pred} {s.pred === 1 ? '(TAKEN)' : '(NOT TAKEN)'}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
};
