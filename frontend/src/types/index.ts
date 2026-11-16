/** Type definitions matching the BranchLab backend API and WebSocket schemas. */

export type OperatingMode = 'disconnected' | 'simulation' | 'hardware';

export interface SystemStatus {
  mode: OperatingMode;
  is_simulated: boolean;
  is_busy: boolean;
  port: string | null;
  baudrate: number | null;
  connected_at: string | null;
  last_ping: string | null;
  telemetry_notice: string;
}

export interface SerialPortInfo {
  device: string;
  description: string;
}

export interface WorkloadInfo {
  id: string;
  name: string;
  description: string;
  default_length: number;
}

export interface WorkloadPreview {
  workload_id: string;
  length: number;
  trace: number[];
  trace_string: string;
  taken_count: number;
  not_taken_count: number;
  taken_ratio_percent: number;
}

export interface BenchmarkSummaryItem {
  run_id: string;
  created_at?: string | null;
  seed?: number | null;
  predictors: string[];
  workloads: string[];
  length?: number | null;
  total_branches?: number | null;
  has_csv: boolean;
  has_json: boolean;
  has_plots: boolean;
  overall_summary?: Record<string, {
    total_branches: number;
    correct_predictions: number;
    accuracy_percent: number;
    misprediction_percent: number;
  }> | null;
}

export interface BenchmarkDetail {
  run_id: string;
  metadata: {
    source: string;
    notice: string;
    length: number;
    seed: number;
    predictors: string[];
    workloads: string[];
    timing_note?: string;
    generated_at?: string;
  };
  overall: Record<string, {
    total_branches: number;
    correct_predictions: number;
    accuracy_percent: number;
    misprediction_percent: number;
  }>;
  workloads: Record<string, string>;
  rows: Array<{
    predictor: string;
    predictor_label: string;
    workload: string;
    total_branches: number;
    correct_predictions: number;
    incorrect_predictions: number;
    accuracy_percent: number;
    misprediction_percent: number;
    source: string;
    source_note: string;
    predictions?: string;
    execution_time_ms?: number;
  }>;
}

// WebSocket Event Schemas

export interface BranchStepEvent {
  type: 'BRANCH_STEP';
  index: number;
  total: number;
  actual: number; // 0 or 1
  predictions: {
    perceptron: number;
    adaptive: number;
    hysteresis: number;
    meta_perceptron: number;
    fsm: number;
  };
  results: {
    perceptron: boolean;
    adaptive: boolean;
    hysteresis: boolean;
    meta_perceptron: boolean;
    fsm: boolean;
  };
  fsm_state_before: {
    integer: number;
    bits: string;
  };
  fsm_state_after: {
    integer: number;
    bits: string;
    name: string;
  };
  errors: Record<string, number>;
  accuracy: Record<string, number>;
  progress_percent: number;
  mode: OperatingMode;
  is_simulated: boolean;
}

export interface ExperimentInitEvent {
  type: 'EXPERIMENT_INIT';
  workload_id: string;
  total_branches: number;
  delay: number;
  mode: OperatingMode;
  is_simulated: boolean;
  initial_fsm_state: {
    integer: number;
    bits: string;
    name: string;
  };
  telemetry_notice: string;
}

export interface ExperimentCompleteEvent {
  type: 'EXPERIMENT_COMPLETE';
  total_branches: number;
  errors: Record<string, number>;
  final_accuracy: Record<string, number>;
  mode: OperatingMode;
  is_simulated: boolean;
}

export interface ConnectedEvent {
  type: 'CONNECTED';
  mode: OperatingMode;
  is_simulated: boolean;
  is_busy: boolean;
  telemetry_notice: string;
}

export type WsEvent =
  | ConnectedEvent
  | ExperimentInitEvent
  | BranchStepEvent
  | ExperimentCompleteEvent
  | { type: 'EXPERIMENT_PAUSED'; index: number; total: number }
  | { type: 'EXPERIMENT_RESUMED'; index: number; total: number }
  | { type: 'DELAY_UPDATED'; delay: number }
  | { type: 'EXPERIMENT_STOPPED'; processed?: number; total?: number }
  | { type: 'EXPERIMENT_RESET'; mode: OperatingMode; is_simulated: boolean }
  | { type: 'ERROR'; message: string };

// Predictor metadata definitions
export interface PredictorMeta {
  key: string;
  label: string;
  display_name: string;
  color: string;
  pin: string;
  is_hardware: boolean;
  description: string;
}

export const PREDICTORS_INFO: Record<string, PredictorMeta> = {
  perceptron: {
    key: 'perceptron',
    label: 'Perceptron',
    display_name: 'Perceptron Predictor',
    color: '#38BDF8', // Sky Blue
    pin: 'D8',
    is_hardware: false,
    description: 'Dynamic neural predictor (history=8, threshold=10, 9 signed weights) — Drives Arduino pin D8 (LED ON = TAKEN, OFF = NOT TAKEN)',
  },
  adaptive: {
    key: 'adaptive',
    label: 'Adaptive',
    display_name: 'Adaptive Two-Level',
    color: '#F59E0B', // Amber
    pin: 'D9',
    is_hardware: false,
    description: 'Two-level correlation predictor (4-bit GHR, 16 2-bit saturating counters) — Drives Arduino pin D9 (LED ON = TAKEN, OFF = NOT TAKEN)',
  },
  hysteresis: {
    key: 'hysteresis',
    label: 'Hysteresis',
    display_name: 'Hysteresis Predictor',
    color: '#10B981', // Emerald
    pin: 'D10',
    is_hardware: false,
    description: 'Direction flip filter requiring 2 consecutive contrary outcomes — Drives Arduino pin D10 (LED ON = TAKEN, OFF = NOT TAKEN)',
  },
  meta_perceptron: {
    key: 'meta_perceptron',
    label: 'Meta-Perceptron',
    display_name: 'Meta-Perceptron Combiner',
    color: '#E879F9', // Magenta
    pin: 'D11',
    is_hardware: false,
    description: 'Hybrid combiner dynamically weighting base predictions — Drives Arduino pin D11 (LED ON = TAKEN, OFF = NOT TAKEN)',
  },
  three_bit_fsm: {
    key: 'three_bit_fsm',
    label: 'Three-Bit FSM',
    display_name: 'Three-Bit Saturating FSM (Python Reference Model)',
    color: '#818CF8', // Indigo
    pin: 'D12 (t2)',
    is_hardware: false, // Software benchmark uses Python reference model
    description: '4-state saturating FSM software model (t1, t2, t3) matching physical 74HC IC logic — pin D12 driven by t2 in hardware',
  },
  fsm: {
    key: 'fsm',
    label: 'Three-Bit FSM',
    display_name: 'Three-Bit Saturating FSM',
    color: '#818CF8', // Indigo
    pin: 'D12 (t2)',
    is_hardware: true,
    description: '4-state saturating FSM implemented in 3 physical bits (t1, t2, t3) via 74HC ICs — Driven by t2 on Arduino pin D12 (LED ON = TAKEN, OFF = NOT TAKEN)',
  },
};

export const ORDERED_PREDICTOR_KEYS = [
  'perceptron',
  'adaptive',
  'hysteresis',
  'meta_perceptron',
  'three_bit_fsm',
] as const;

export const ORDERED_LIVE_PREDICTOR_KEYS = [
  'perceptron',
  'adaptive',
  'hysteresis',
  'meta_perceptron',
  'fsm',
] as const;

export function getPredictorMeta(key: string): PredictorMeta {
  if (key === 'three_bit_fsm' || key === 'fsm') {
    return PREDICTORS_INFO[key] || PREDICTORS_INFO.three_bit_fsm || PREDICTORS_INFO.fsm;
  }
  return PREDICTORS_INFO[key] || {
    key,
    label: key,
    display_name: key,
    color: '#38BDF8',
    pin: 'Unknown',
    is_hardware: false,
    description: '',
  };
}

export function getPredictorStats(
  overall: Record<string, { total_branches: number; correct_predictions: number; accuracy_percent: number; misprediction_percent: number }> | undefined,
  key: string
) {
  if (!overall) return undefined;
  if (overall[key]) return overall[key];
  if (key === 'three_bit_fsm' && overall['fsm']) return overall['fsm'];
  if (key === 'fsm' && overall['three_bit_fsm']) return overall['three_bit_fsm'];
  return undefined;
}
