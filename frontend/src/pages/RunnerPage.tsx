import React, { useState, useEffect } from 'react';
import { useBackend } from '../context/BackendContext';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { LedIndicator } from '../components/common/LedIndicator';
import { FsmStateNode } from '../components/common/FsmStateNode';
import { PREDICTORS_INFO, ORDERED_LIVE_PREDICTOR_KEYS, BranchStepEvent, WsEvent } from '../types';
import { wsService } from '../services/websocket';
import {
  Play,
  Pause,
  StepForward,
  Square,
  RotateCcw,
  Radio,
  Activity,
} from 'lucide-react';

export const RunnerPage: React.FC = () => {
  const { status, workloads, latestStep, latestFsmBits } = useBackend();

  const [selectedWorkload, setSelectedWorkload] = useState<string>('loop');
  const [length, setLength] = useState<number>(20);
  const [delay, setDelay] = useState<number>(0.4);
  const [seed, setSeed] = useState<number>(12345);

  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [isPaused, setIsPaused] = useState<boolean>(false);
  const [currentStep, setCurrentStep] = useState<BranchStepEvent | null>(latestStep);
  const [logHistory, setLogHistory] = useState<BranchStepEvent[]>(latestStep ? [latestStep] : []);
  const [completionNotice, setCompletionNotice] = useState<string | null>(null);

  useEffect(() => {
    wsService.connect();

    const unsubscribe = wsService.subscribe((event: WsEvent) => {
      if (event.type === 'EXPERIMENT_INIT') {
        setIsRunning(true);
        setIsPaused(false);
        setCompletionNotice(null);
        setCurrentStep(null);
        setLogHistory([]);
      } else if (event.type === 'BRANCH_STEP') {
        setCurrentStep(event);
        setLogHistory((prev) => [event, ...prev.slice(0, 49)]); // Keep last 50
      } else if (event.type === 'EXPERIMENT_PAUSED') {
        setIsPaused(true);
      } else if (event.type === 'EXPERIMENT_RESUMED') {
        setIsPaused(false);
      } else if (event.type === 'EXPERIMENT_STOPPED') {
        setIsRunning(false);
        setIsPaused(false);
      } else if (event.type === 'EXPERIMENT_COMPLETE') {
        setIsRunning(false);
        setIsPaused(false);
        setCompletionNotice(
          `Experiment completed. Processed ${event.total_branches} branches.`
        );
      } else if (event.type === 'EXPERIMENT_RESET') {
        setIsRunning(false);
        setIsPaused(false);
        setCurrentStep(null);
        setLogHistory([]);
        setCompletionNotice(null);
      }
    });

    return () => {
      unsubscribe();
    };
  }, []);

  // Synchronize state when telemetry is cleared externally (e.g., reset or disconnect)
  useEffect(() => {
    if (!latestStep && currentStep) {
      setCurrentStep(null);
      setLogHistory([]);
      setCompletionNotice(null);
      setIsRunning(false);
      setIsPaused(false);
    }
  }, [latestStep, currentStep]);

  const handleStart = () => {
    setCompletionNotice(null);
    wsService.start({
      workload_id: selectedWorkload,
      length,
      delay,
      seed,
    });
  };

  const handlePause = () => wsService.pause();
  const handleResume = () => wsService.resume();
  const handleStep = () => wsService.step();
  const handleStop = () => wsService.stop();
  const handleReset = () => wsService.reset();

  const handleDelayChange = (newDelay: number) => {
    setDelay(newDelay);
    if (isRunning) {
      wsService.setDelay(newDelay);
    }
  };

  const fsmBits = currentStep?.fsm_state_after.bits || latestFsmBits || '100';

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 tracking-tight">Interactive Experiment Runner</h2>
          <p className="text-xs text-slate-400 mt-1">
            Execute branch workloads step-by-step or continuously, observing live LED states and physical IC updates.
          </p>
        </div>

        {/* Operating Mode Indicator */}
        <div className="flex items-center gap-2">
          {status?.mode === 'hardware' ? (
            <Badge variant="emerald" pulse>
              <Radio className="w-3.5 h-3.5" /> Hardware
            </Badge>
          ) : status?.mode === 'simulation' ? (
            <Badge variant="amber">
              <Activity className="w-3.5 h-3.5" /> Simulation
            </Badge>
          ) : (
            <Badge variant="slate">
              Disconnected
            </Badge>
          )}
        </div>
      </div>

      {completionNotice && (
        <div className="p-3.5 rounded-lg bg-emerald-950/40 border border-emerald-800 text-emerald-300 text-xs font-medium">
          {completionNotice}
        </div>
      )}

      {/* Control Bar and Configuration */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card title="Workload Configuration" subtitle="Select trace generation parameters">
          <div className="space-y-3.5 text-xs">
            <div>
              <label className="text-slate-300 font-medium block mb-1">Workload</label>
              <select
                value={selectedWorkload}
                onChange={(e) => setSelectedWorkload(e.target.value)}
                disabled={isRunning}
                className="w-full bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
              >
                {workloads.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-slate-300 font-medium block mb-1">Trace Length</label>
                <input
                  type="number"
                  min="5"
                  max="1000"
                  value={length}
                  onChange={(e) => setLength(Number(e.target.value))}
                  disabled={isRunning}
                  className="w-full bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
                />
              </div>

              <div>
                <label className="text-slate-300 font-medium block mb-1">Random Seed</label>
                <input
                  type="number"
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value))}
                  disabled={isRunning}
                  className="w-full bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-slate-300 font-medium">Execution Delay</label>
                <span className="font-mono text-indigo-400 font-semibold">{delay.toFixed(2)}s</span>
              </div>
              <input
                type="range"
                min="0.0"
                max="2.0"
                step="0.05"
                value={delay}
                onChange={(e) => handleDelayChange(Number(e.target.value))}
                className="w-full accent-indigo-500 bg-surface-elevated rounded-lg h-2 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500 font-mono mt-1">
                <span>0.0s (Full Speed)</span>
                <span>1.0s (LED Readable)</span>
                <span>2.0s</span>
              </div>
            </div>
          </div>
        </Card>

        {/* Execution Controls */}
        <Card title="Execution Controller" subtitle="Bidirectional stepping & playback control" className="lg:col-span-2">
          <div className="flex flex-wrap items-center gap-3 py-2">
            {!isRunning ? (
              <button
                onClick={handleStart}
                className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-xs shadow-lg shadow-indigo-600/30 transition-all"
              >
                <Play className="w-4 h-4 fill-current" /> Start Experiment
              </button>
            ) : isPaused ? (
              <button
                onClick={handleResume}
                className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium text-xs shadow-lg shadow-emerald-600/30 transition-all"
              >
                <Play className="w-4 h-4 fill-current" /> Resume
              </button>
            ) : (
              <button
                onClick={handlePause}
                className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white font-medium text-xs shadow-lg shadow-amber-600/30 transition-all"
              >
                <Pause className="w-4 h-4 fill-current" /> Pause
              </button>
            )}

            <button
              onClick={handleStep}
              disabled={!isRunning && logHistory.length === 0}
              className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-surface-elevated hover:bg-surface-hover text-slate-200 border border-border-subtle font-medium text-xs transition-all disabled:opacity-40"
            >
              <StepForward className="w-4 h-4" /> Single Step
            </button>

            <button
              onClick={handleStop}
              disabled={!isRunning}
              className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-rose-950/40 hover:bg-rose-950 text-rose-300 border border-rose-800/40 font-medium text-xs transition-all disabled:opacity-40"
            >
              <Square className="w-4 h-4 fill-current" /> Stop
            </button>

            <button
              onClick={handleReset}
              className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-surface-elevated hover:bg-surface-hover text-slate-300 border border-border-subtle font-medium text-xs transition-all"
            >
              <RotateCcw className="w-4 h-4" /> Reset
            </button>
          </div>

          {/* Current Step Telemetry Card */}
          <div className="mt-4 p-4 rounded-xl bg-surface-elevated/70 border border-border-subtle font-mono text-xs">
            <div className="flex items-center justify-between mb-3 text-slate-400">
              <span>
                BRANCH {currentStep ? currentStep.index + 1 : 0} / {currentStep ? currentStep.total : length}
              </span>
              <span>
                PROGRESS: {currentStep ? `${currentStep.progress_percent}%` : '0%'}
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-6 gap-3 text-center">
              <div className="p-2 rounded bg-surface border border-border-subtle">
                <div className="text-[10px] text-slate-500">ACTUAL</div>
                <div className={`text-base font-bold ${currentStep?.actual === 1 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {currentStep ? (currentStep.actual === 1 ? 'TAKEN' : 'NOT TAKEN') : '---'}
                </div>
              </div>

              {ORDERED_LIVE_PREDICTOR_KEYS.map((key) => {
                const info = PREDICTORS_INFO[key];
                const pred = currentStep?.predictions[key as keyof typeof currentStep.predictions];
                const isCorrect = currentStep?.results[key as keyof typeof currentStep.results];
                return (
                  <div key={info.key} className="p-2 rounded bg-surface border border-border-subtle">
                    <div className="text-[10px] text-slate-400 truncate">{info.label}</div>
                    <div className="text-sm font-bold mt-0.5" style={{ color: info.color }}>
                      {pred !== undefined ? (pred === 1 ? 'T' : 'N') : '-'}
                    </div>
                    <div className="text-[9px] mt-0.5">
                      {isCorrect !== undefined ? (
                        isCorrect ? (
                          <span className="text-emerald-400 font-bold">OK</span>
                        ) : (
                          <span className="text-rose-400 font-bold">MISS</span>
                        )
                      ) : (
                        <span className="text-slate-600">-</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </Card>
      </div>

      {/* Live Option A LED Display & FSM Node State */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card
            title="Option A Live Prediction LEDs (D8–D12)"
            subtitle="Live Pin Allocation: D8 (Perceptron) | D9 (Adaptive) | D10 (Hysteresis) | D11 (Meta-Perceptron) | D12 (Physical FSM)"
          >
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <LedIndicator
                pin="D8"
                name="Perceptron"
                isOn={Boolean(currentStep?.predictions && currentStep.predictions.perceptron === 1)}
                colorHex="#38BDF8"
              />
              <LedIndicator
                pin="D9"
                name="Adaptive"
                isOn={Boolean(currentStep?.predictions && currentStep.predictions.adaptive === 1)}
                colorHex="#F59E0B"
              />
              <LedIndicator
                pin="D10"
                name="Hysteresis"
                isOn={Boolean(currentStep?.predictions && currentStep.predictions.hysteresis === 1)}
                colorHex="#10B981"
              />
              <LedIndicator
                pin="D11"
                name="Meta-Perc"
                isOn={Boolean(currentStep?.predictions && currentStep.predictions.meta_perceptron === 1)}
                colorHex="#E879F9"
              />
              <LedIndicator
                pin="D12"
                name="Physical FSM"
                isOn={Boolean(currentStep?.predictions && currentStep.predictions.fsm === 1)}
                colorHex="#818CF8"
                isHardware={currentStep ? !currentStep.is_simulated : status?.mode === 'hardware'}
              />
            </div>
            <div className="mt-3 pt-2.5 border-t border-border-subtle flex flex-col sm:flex-row items-center justify-between text-[10px] font-mono text-slate-400 gap-1">
              <span className="text-slate-300 font-medium">LOGIC: LED ON = TAKEN (1) | LED OFF = NOT TAKEN (0)</span>
              <span className="text-slate-500">Live Step Telemetry</span>
            </div>
          </Card>
        </div>

        <div>
          <FsmStateNode
            currentBits={fsmBits}
            mode={
              currentStep
                ? (currentStep.is_simulated ? 'simulation' : 'hardware')
                : (status?.mode || 'disconnected')
            }
            isHardware={currentStep ? !currentStep.is_simulated : status?.mode === 'hardware'}
          />
        </div>
      </div>

      {/* Rolling Branch History Table */}
      <Card title="Branch Execution Log" subtitle="Real-time trace history and verification records">
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-border-subtle text-slate-400 text-[11px]">
                <th className="py-2.5 px-3">#</th>
                <th className="py-2.5 px-3">Actual</th>
                <th className="py-2.5 px-3">Perceptron</th>
                <th className="py-2.5 px-3">Adaptive</th>
                <th className="py-2.5 px-3">Hysteresis</th>
                <th className="py-2.5 px-3">Meta</th>
                <th className="py-2.5 px-3">FSM (D6)</th>
                <th className="py-2.5 px-3">FSM State</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle/50">
              {logHistory.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-slate-500 font-sans">
                    No branches executed yet. Click &quot;Start Experiment&quot; to begin.
                  </td>
                </tr>
              ) : (
                logHistory.map((step) => (
                  <tr key={step.index} className="hover:bg-surface-elevated/40">
                    <td className="py-2 px-3 text-slate-400">{step.index + 1}</td>
                    <td className="py-2 px-3">
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                          step.actual === 1
                            ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                            : 'bg-rose-950 text-rose-400 border border-rose-800'
                        }`}
                      >
                        {step.actual === 1 ? 'TAKEN' : 'NOT TAKEN'}
                      </span>
                    </td>
                    <td className="py-2 px-3">
                      <span className={step.results.perceptron ? 'text-emerald-400' : 'text-rose-400 font-bold'}>
                        {step.predictions.perceptron === 1 ? 'T' : 'N'} ({step.results.perceptron ? 'OK' : 'MISS'})
                      </span>
                    </td>
                    <td className="py-2 px-3">
                      <span className={step.results.adaptive ? 'text-emerald-400' : 'text-rose-400 font-bold'}>
                        {step.predictions.adaptive === 1 ? 'T' : 'N'} ({step.results.adaptive ? 'OK' : 'MISS'})
                      </span>
                    </td>
                    <td className="py-2 px-3">
                      <span className={step.results.hysteresis ? 'text-emerald-400' : 'text-rose-400 font-bold'}>
                        {step.predictions.hysteresis === 1 ? 'T' : 'N'} ({step.results.hysteresis ? 'OK' : 'MISS'})
                      </span>
                    </td>
                    <td className="py-2 px-3">
                      <span className={step.results.meta_perceptron ? 'text-emerald-400' : 'text-rose-400 font-bold'}>
                        {step.predictions.meta_perceptron === 1 ? 'T' : 'N'} ({step.results.meta_perceptron ? 'OK' : 'MISS'})
                      </span>
                    </td>
                    <td className="py-2 px-3">
                      <span className={step.results.fsm ? 'text-emerald-400 font-semibold' : 'text-rose-400 font-bold'}>
                        {step.predictions.fsm === 1 ? 'T' : 'N'} ({step.results.fsm ? 'OK' : 'MISS'})
                      </span>
                    </td>
                    <td className="py-2 px-3 text-slate-300">
                      {step.fsm_state_before.bits} → {step.fsm_state_after.bits}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
