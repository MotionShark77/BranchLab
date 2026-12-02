import React from 'react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';

export const PredictorsPage: React.FC = () => {
  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div>
        <h2 className="text-xl font-bold text-slate-100 tracking-tight">Predictor Architectures & Specifications</h2>
        <p className="text-xs text-slate-400 mt-1">
          Detailed mathematical, microarchitectural, and Option A physical hardware pin specifications for all five BranchLab prediction mechanisms.
        </p>
      </div>

      {/* Hardware LED Summary Banner */}
      <div className="p-3.5 rounded-xl bg-slate-900 border border-border-subtle text-xs text-slate-300 flex flex-col md:flex-row md:items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="font-mono px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 border border-indigo-800 text-[10px] font-bold">
            OPTION A HARDWARE MAPPING
          </span>
          <span className="text-slate-300">
            D8 = Perceptron | D9 = Adaptive | D10 = Hysteresis | D11 = Meta-Perc | D12 = Physical FSM
          </span>
        </div>
        <div className="font-mono text-[11px] text-emerald-400 font-semibold">
          LED ON = TAKEN (1) | LED OFF = NOT TAKEN (0)
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {/* Perceptron Card */}
        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-sky-400" />
              <h3 className="text-base font-semibold text-slate-100">Perceptron</h3>
            </div>
            <div className="flex items-center gap-1.5">
              <Badge variant="blue" size="sm">Pin D8</Badge>
              <Badge variant="blue" size="sm">SW Model</Badge>
            </div>
          </div>
          <p className="text-xs text-slate-400">
            Statistical neural branch predictor inspired by Jiménez & Lin. Computes a signed linear score based on global branch history.
          </p>
          <div className="p-3 rounded-lg bg-surface-elevated font-mono text-[11px] text-slate-300 space-y-1">
            <div className="text-sky-400 font-semibold">// Microarchitectural State</div>
            <div>Weights: 9 signed 16-bit integers</div>
            <div>History: 8-bit vector x ∈ &#123;+1, -1&#125;</div>
            <div>Threshold: θ = 10, Learning Rate: η = 1</div>
            <div>Prediction: Taken if score ≥ 0</div>
            <div className="pt-1 text-slate-400 border-t border-border-subtle/50">
              LED Display: Arduino <strong className="text-sky-300">Pin D8</strong> (ON=1, OFF=0)
            </div>
          </div>
        </Card>

        {/* Adaptive Card */}
        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-amber-400" />
              <h3 className="text-base font-semibold text-slate-100">Adaptive Two-Level</h3>
            </div>
            <div className="flex items-center gap-1.5">
              <Badge variant="amber" size="sm">Pin D9</Badge>
              <Badge variant="amber" size="sm">SW Model</Badge>
            </div>
          </div>
          <p className="text-xs text-slate-400">
            Two-level correlation predictor inspired by Yeh & Patt. Uses a Global History Register (GHR) to index into a Pattern History Table (PHT).
          </p>
          <div className="p-3 rounded-lg bg-surface-elevated font-mono text-[11px] text-slate-300 space-y-1">
            <div className="text-amber-400 font-semibold">// Microarchitectural State</div>
            <div>GHR: 4-bit shift register (0–15)</div>
            <div>PHT: 16 × 2-bit saturating counters (0–3)</div>
            <div>Reset State: GHR = 0000, counters = 1</div>
            <div>Prediction: Counter MSB (Taken if counter ≥ 2)</div>
            <div className="pt-1 text-slate-400 border-t border-border-subtle/50">
              LED Display: Arduino <strong className="text-amber-300">Pin D9</strong> (ON=1, OFF=0)
            </div>
          </div>
        </Card>

        {/* Hysteresis Card */}
        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-emerald-400" />
              <h3 className="text-base font-semibold text-slate-100">Hysteresis</h3>
            </div>
            <div className="flex items-center gap-1.5">
              <Badge variant="emerald" size="sm">Pin D10</Badge>
              <Badge variant="emerald" size="sm">SW Model</Badge>
            </div>
          </div>
          <p className="text-xs text-slate-400">
            Custom consecutive-miss hysteresis predictor. Filters high-frequency toggling by requiring consecutive contrary outcomes before flipping direction.
          </p>
          <div className="p-3 rounded-lg bg-surface-elevated font-mono text-[11px] text-slate-300 space-y-1">
            <div className="text-emerald-400 font-semibold">// Microarchitectural State</div>
            <div>Direction: 1-bit direction (0=NT, 1=T)</div>
            <div>Contrary: 1-bit miss counter c ∈ &#123;0, 1&#125;</div>
            <div>Threshold: 2 consecutive contrary outcomes</div>
            <div>Update: Match resets c=0; 2 misses flip direction</div>
            <div className="pt-1 text-slate-400 border-t border-border-subtle/50">
              LED Display: Arduino <strong className="text-emerald-300">Pin D10</strong> (ON=1, OFF=0)
            </div>
          </div>
        </Card>

        {/* Meta-Perceptron Card */}
        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-fuchsia-400" />
              <h3 className="text-base font-semibold text-slate-100">Meta-Perceptron</h3>
            </div>
            <div className="flex items-center gap-1.5">
              <Badge variant="rose" size="sm">Pin D11</Badge>
              <Badge variant="rose" size="sm">SW Model</Badge>
            </div>
          </div>
          <p className="text-xs text-slate-400">
            Second-level learned combiner that takes base predictions from Perceptron, Adaptive, and Hysteresis to dynamically weight the most accurate model.
          </p>
          <div className="p-3 rounded-lg bg-surface-elevated font-mono text-[11px] text-slate-300 space-y-1">
            <div className="text-fuchsia-400 font-semibold">// Microarchitectural State</div>
            <div>Inputs: [1 (bias), P_perc, P_adap, P_hyst] ∈ &#123;±1&#125;</div>
            <div>Weights: [w0, w1, w2, w3], init [0, 1, 1, 1]</div>
            <div>Training: Perceptron update on actual outcome</div>
            <div>Prediction: Taken if w · x ≥ 0</div>
            <div className="pt-1 text-slate-400 border-t border-border-subtle/50">
              LED Display: Arduino <strong className="text-fuchsia-300">Pin D11</strong> (ON=1, OFF=0)
            </div>
          </div>
        </Card>

        {/* Three-Bit FSM Card */}
        <Card className="space-y-3 lg:col-span-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-indigo-400" />
              <h3 className="text-base font-semibold text-slate-100">Three-Bit Saturating FSM (Hardware)</h3>
            </div>
            <div className="flex items-center gap-1.5">
              <Badge variant="indigo" size="sm">Pin D12</Badge>
              <Badge variant="indigo" size="sm">Hardware 74HC ICs / HW</Badge>
            </div>
          </div>
          <p className="text-xs text-slate-400">
            A 4-state saturating machine implemented using discrete 74HC-series digital logic flip-flops and logic gates. The state is clocked by Arduino Uno pin D3, and the output bit t2 is read via pin D6 to drive physical LED D12.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
            <div className="p-3 rounded-lg bg-surface-elevated font-mono text-[11px] text-slate-300 space-y-1">
              <div className="text-indigo-400 font-semibold">// Next-State Equations</div>
              <div>t1&apos; = X ∨ t2</div>
              <div>t2&apos; = (X ∧ t1) ∨ t3   (Prediction = t2)</div>
              <div>t3&apos; = X ∧ t2</div>
              <div className="text-slate-400 pt-1 border-t border-border-subtle/50">
                LED Display: Arduino <strong className="text-indigo-300">Pin D12</strong> (Driven by t2; ON=1, OFF=0)
              </div>
              <div className="text-slate-500 pt-0.5 text-[10px]">
                Circuit Pins: D2=X, D3=CLK, D4=RESET_N, D5=t1, D6=t2, D7=t3
              </div>
            </div>
            <div className="p-3 rounded-lg bg-surface-elevated font-mono text-[11px] text-slate-300 space-y-1">
              <div className="text-indigo-400 font-semibold">// Reachable States</div>
              <div>000: Strongly Not Taken (Pred = 0)</div>
              <div>100: Weakly Not Taken [RESET] (Pred = 0)</div>
              <div>110: Weakly Taken (Pred = 1)</div>
              <div>111: Strongly Taken (Pred = 1)</div>
              <div className="text-emerald-400/90 pt-1">Fault Latching: Any other state triggers ERROR,HW_FAULT</div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
