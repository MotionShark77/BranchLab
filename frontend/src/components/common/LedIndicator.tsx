import React from 'react';

interface LedIndicatorProps {
  pin: string;
  name: string;
  isOn: boolean;
  colorHex?: string;
  isHardware?: boolean;
}

export const LedIndicator: React.FC<LedIndicatorProps> = ({
  pin,
  name,
  isOn,
  colorHex = '#38BDF8',
  isHardware = false,
}) => {
  return (
    <div className="flex flex-col items-center p-3 rounded-lg bg-surface-elevated border border-border-subtle text-center">
      <span className="text-[10px] font-mono text-slate-400 mb-1 flex items-center gap-1">
        {pin}
        {isHardware ? (
          <span className="text-[9px] px-1 py-0.2 rounded bg-indigo-950 text-indigo-300 border border-indigo-800 font-semibold">
            HW
          </span>
        ) : (
          <span className="text-[9px] px-1 py-0.2 rounded bg-slate-800 text-slate-400 border border-slate-700">
            SW
          </span>
        )}
      </span>

      {/* Photorealistic LED Lamp */}
      <div className="relative my-2">
        <div
          className="w-7 h-7 rounded-full border-2 transition-all duration-150 flex items-center justify-center"
          style={{
            borderColor: isOn ? colorHex : '#334155',
            backgroundColor: isOn ? colorHex : '#1E293B',
            boxShadow: isOn
              ? `0 0 12px ${colorHex}, 0 0 24px ${colorHex}80, inset 0 0 6px #ffffffaa`
              : 'inset 0 2px 4px rgba(0,0,0,0.6)',
          }}
        >
          {isOn && <div className="w-2 h-2 rounded-full bg-white/70 filter blur-[0.5px]" />}
        </div>
      </div>

      <span className="text-xs font-medium text-slate-200 truncate w-full">{name}</span>
      <span
        className={`text-[10px] font-mono mt-1 font-semibold ${
          isOn ? 'text-emerald-400' : 'text-slate-500'
        }`}
      >
        {isOn ? 'TAKEN (1)' : 'NOT TAKEN (0)'}
      </span>
    </div>
  );
};
