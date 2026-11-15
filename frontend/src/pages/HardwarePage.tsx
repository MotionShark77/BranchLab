import React, { useState } from 'react';
import { useBackend } from '../context/BackendContext';
import { Card } from '../components/common/Card';
import { LedIndicator } from '../components/common/LedIndicator';
import { FsmStateNode } from '../components/common/FsmStateNode';
import {
  Usb,
  Power,
  RefreshCw,
  AlertTriangle,
  Info,
} from 'lucide-react';

export const HardwarePage: React.FC = () => {
  const {
    status,
    ports,
    refreshPorts,
    connectHardware,
    disconnect,
    error,
  } = useBackend();

  const [selectedPort, setSelectedPort] = useState<string>('');
  const [isConnecting, setIsConnecting] = useState<boolean>(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const isHardware = status?.mode === 'hardware';
  const isSimulated = status?.mode === 'simulation';

  const handleConnect = async () => {
    if (!selectedPort) return;
    setIsConnecting(true);
    setActionError(null);
    try {
      await connectHardware(selectedPort);
    } catch (err: any) {
      setActionError(err.message || 'Failed to connect to device');
    } finally {
      setIsConnecting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div>
        <h2 className="text-xl font-bold text-slate-100 tracking-tight">Hardware Subsystem & Serial Hub</h2>
        <p className="text-xs text-slate-400 mt-1">
          Monitor physical Arduino Uno communication, digital logic control bus lines, and Option A five-LED prediction array.
        </p>
      </div>

      {/* Operating Mode Provenance Notice */}
      <div
        className={`p-3.5 rounded-lg border text-xs flex items-center gap-2.5 font-mono ${
          isHardware
            ? 'bg-emerald-950/30 border-emerald-800 text-emerald-300'
            : isSimulated
            ? 'bg-amber-950/30 border-amber-800 text-amber-300'
            : 'bg-slate-900 border-border-subtle text-slate-400'
        }`}
      >
        <Info className="w-4 h-4 shrink-0 text-current" />
        <div>
          <span className="font-bold">
            {isHardware
              ? 'PHYSICAL HARDWARE TELEMETRY ACTIVE:'
              : isSimulated
              ? 'SIMULATION MODE (NO HARDWARE CONNECTED):'
              : 'HARDWARE DISCONNECTED:'}
          </span>{' '}
          {status?.telemetry_notice || 'Connect to an Arduino Uno port to enable physical IC telemetry.'}
        </div>
      </div>

      {(error || actionError) && (
        <div className="p-3.5 rounded-lg bg-rose-950/40 border border-rose-900 text-rose-300 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
          <span>{actionError || error}</span>
        </div>
      )}

      {/* Connection & Port Control Card */}
      <Card
        title="USB Serial Connection & Device Control"
        subtitle="Manage the serial connection between the host PC and the Arduino Uno microcontroller"
        action={
          <button
            onClick={() => refreshPorts()}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-surface-elevated text-xs font-mono text-slate-300 hover:text-white border border-border-subtle transition-all"
          >
            <RefreshCw className="w-3 h-3" /> Rescan Ports
          </button>
        }
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
          <div className="space-y-2">
            <label className="text-xs font-medium text-slate-300 block">Available USB-Serial Ports</label>
            <div className="flex gap-2">
              <select
                value={selectedPort}
                onChange={(e) => setSelectedPort(e.target.value)}
                disabled={isHardware}
                className="flex-1 bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-indigo-500"
              >
                <option value="">-- Select a port --</option>
                {ports.map((p) => (
                  <option key={p.device} value={p.device}>
                    {p.device} {p.description ? `(${p.description})` : ''}
                  </option>
                ))}
              </select>
            </div>
            <p className="text-[10px] text-slate-500 font-mono">Baudrate: 9600 8N1 (BranchLab Standard)</p>
          </div>

          <div className="flex flex-col gap-2">
            <span className="text-xs font-medium text-slate-300">Action</span>
            {isHardware ? (
              <button
                onClick={() => disconnect()}
                className="flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-rose-950/60 hover:bg-rose-950 text-rose-300 border border-rose-800/80 text-xs font-medium transition-all"
              >
                <Power className="w-4 h-4" /> Disconnect Hardware
              </button>
            ) : (
              <button
                onClick={handleConnect}
                disabled={!selectedPort || isConnecting}
                className="flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-medium transition-all shadow-md shadow-indigo-600/30"
              >
                <Usb className="w-4 h-4" />
                {isConnecting ? 'Connecting...' : 'Connect to Arduino'}
              </button>
            )}
          </div>

          {/* Connection Status Box */}
          <div className="p-3.5 rounded-lg bg-surface-elevated/70 border border-border-subtle text-xs space-y-1.5 font-mono">
            <div className="flex items-center justify-between text-slate-400">
              <span>Status:</span>
              <span className="font-semibold text-slate-200 uppercase">{status?.mode}</span>
            </div>
            <div className="flex items-center justify-between text-slate-400">
              <span>Mode:</span>
              <span className={status?.is_simulated ? 'text-amber-400' : 'text-emerald-400'}>
                {status?.is_simulated ? 'Software Simulation' : 'Physical Hardware'}
              </span>
            </div>
            <div className="flex items-center justify-between text-slate-400">
              <span>Last Handshake:</span>
              <span className="text-slate-300">{status?.last_ping || 'None'}</span>
            </div>
          </div>
        </div>
      </Card>

      {/* Option A Five-LED Display Card */}
      <Card
        title="Option A Five-LED Prediction Display (Pins D8–D12)"
        subtitle="Physical Pin Allocation: D8 (Perceptron) | D9 (Adaptive) | D10 (Hysteresis) | D11 (Meta-Perceptron) | D12 (Physical FSM)"
      >
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          <LedIndicator pin="D8" name="Perceptron" isOn={false} colorHex="#38BDF8" />
          <LedIndicator pin="D9" name="Adaptive" isOn={false} colorHex="#F59E0B" />
          <LedIndicator pin="D10" name="Hysteresis" isOn={false} colorHex="#10B981" />
          <LedIndicator pin="D11" name="Meta-Perc" isOn={false} colorHex="#E879F9" />
          <LedIndicator pin="D12" name="Three-Bit FSM" isOn={false} colorHex="#818CF8" isHardware={status?.mode === 'hardware'} />
        </div>
        <div className="mt-3 pt-2.5 border-t border-border-subtle flex flex-col sm:flex-row items-center justify-between text-[10px] font-mono text-slate-400 gap-1">
          <span className="text-slate-300 font-medium">LOGIC: LED ON = TAKEN (1) | LED OFF = NOT TAKEN (0)</span>
          <span className="text-slate-500">D8–D11 Software via Serial LEDS | D12 Driven by Physical t2</span>
        </div>
      </Card>

      {/* Physical Digital Logic Pin Bus */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card
          title="FSM Circuit Pin Assignment (Schematic Reference)"
          subtitle="Discrete 74HC IC connections on the breadboard"
        >
          <div className="p-2.5 mb-3 rounded bg-slate-900 border border-border-subtle text-[11px] text-slate-400">
            <span className="font-bold text-slate-300">NOTE:</span> These lines document the physical pin allocations defined in firmware. Real-time pin telemetry is sampled during active experiment execution.
          </div>
          <div className="space-y-2.5 font-mono text-xs">
            <div className="p-2.5 rounded bg-surface-elevated border border-border-subtle flex items-center justify-between">
              <span className="text-slate-300 font-semibold">D2: Outcome X (Output)</span>
              <span className="text-slate-400">Driven before clock pulse</span>
            </div>
            <div className="p-2.5 rounded bg-surface-elevated border border-border-subtle flex items-center justify-between">
              <span className="text-slate-300 font-semibold">D3: Clock CLK (Output)</span>
              <span className="text-slate-400">10µs rising edge pulse</span>
            </div>
            <div className="p-2.5 rounded bg-surface-elevated border border-border-subtle flex items-center justify-between">
              <span className="text-slate-300 font-semibold">D4: Reset RESET_N (Output)</span>
              <span className="text-slate-400">Active-low pulse (100µs)</span>
            </div>
            <div className="p-2.5 rounded bg-surface-elevated border border-border-subtle flex items-center justify-between">
              <span className="text-indigo-300 font-semibold">D5: State Bit t1 (Input)</span>
              <span className="text-slate-400">Sampled via digitalRead()</span>
            </div>
            <div className="p-2.5 rounded bg-surface-elevated border border-border-subtle flex items-center justify-between">
              <span className="text-indigo-300 font-semibold">D6: State Bit t2 (Input / PREDICTION)</span>
              <span className="text-emerald-400 font-semibold">FSM Output Bit → Drives D12</span>
            </div>
            <div className="p-2.5 rounded bg-surface-elevated border border-border-subtle flex items-center justify-between">
              <span className="text-indigo-300 font-semibold">D7: State Bit t3 (Input)</span>
              <span className="text-slate-400">Sampled via digitalRead()</span>
            </div>
          </div>
        </Card>

        {/* FSM State Node Visualizer */}
        <div className="space-y-4">
          <FsmStateNode currentBits="100" isHardware={status?.mode === 'hardware'} />
          <div className="p-4 rounded-xl bg-surface border border-border-subtle text-xs text-slate-400 space-y-1.5">
            <h4 className="font-semibold text-slate-200">Hardware Next-State Equations:</h4>
            <p className="font-mono text-indigo-300">t1&apos; = X ∨ t2</p>
            <p className="font-mono text-indigo-300">t2&apos; = (X ∧ t1) ∨ t3</p>
            <p className="font-mono text-indigo-300">t3&apos; = X ∧ t2</p>
            <p className="text-[11px] text-slate-500 pt-1">
              Discrete 74HC ICs: 2× 74HC74 Dual D Flip-Flops, 1× 74HC08 Quad AND, 1× 74HC04 Hex Inverter. Verified via mock harnesses; physical measurement specified for Phase 6C.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
