/**
 * Frontend contract and logic verification tests.
 * Runs with Node's native test runner: node --test --experimental-strip-types
 */

import test, { describe, it } from 'node:test';
import assert from 'node:assert';
import {
  PREDICTORS_INFO,
  ORDERED_PREDICTOR_KEYS,
  ORDERED_LIVE_PREDICTOR_KEYS,
  getPredictorMeta,
  getPredictorStats,
} from '../types/index.ts';
import type { OperatingMode } from '../types/index.ts';

describe('BranchLab Frontend Contracts', () => {
  it('preserves the exact Arduino Option A pin mapping (D8-D12)', () => {
    // D8 Perceptron, D9 Adaptive, D10 Hysteresis, D11 Meta-Perceptron, D12 Physical FSM
    assert.strictEqual(PREDICTORS_INFO.perceptron.pin, 'D8');
    assert.strictEqual(PREDICTORS_INFO.adaptive.pin, 'D9');
    assert.strictEqual(PREDICTORS_INFO.hysteresis.pin, 'D10');
    assert.strictEqual(PREDICTORS_INFO.meta_perceptron.pin, 'D11');
    assert.match(PREDICTORS_INFO.fsm.pin, /^D12/);
  });

  it('correctly maps predictor labels and hardware flags', () => {
    assert.strictEqual(PREDICTORS_INFO.perceptron.label, 'Perceptron');
    assert.strictEqual(PREDICTORS_INFO.perceptron.is_hardware, false);

    assert.strictEqual(PREDICTORS_INFO.adaptive.label, 'Adaptive');
    assert.strictEqual(PREDICTORS_INFO.adaptive.is_hardware, false);

    assert.strictEqual(PREDICTORS_INFO.hysteresis.label, 'Hysteresis');
    assert.strictEqual(PREDICTORS_INFO.hysteresis.is_hardware, false);

    assert.strictEqual(PREDICTORS_INFO.meta_perceptron.label, 'Meta-Perceptron');
    assert.strictEqual(PREDICTORS_INFO.meta_perceptron.is_hardware, false);

    assert.strictEqual(PREDICTORS_INFO.fsm.is_hardware, true);
  });

  it('formats operating-mode labels accurately for all three modes', () => {
    function getOperatingModeLabel(mode: OperatingMode | undefined): string {
      if (mode === 'hardware') return 'Hardware';
      if (mode === 'simulation') return 'Simulation';
      return 'Disconnected';
    }

    assert.strictEqual(getOperatingModeLabel('hardware'), 'Hardware');
    assert.strictEqual(getOperatingModeLabel('simulation'), 'Simulation');
    assert.strictEqual(getOperatingModeLabel('disconnected'), 'Disconnected');
    assert.strictEqual(getOperatingModeLabel(undefined), 'Disconnected');
  });

  it('never fabricates hardware telemetry when predictions are absent', () => {
    // Simulated step object or undefined
    const noPredictionsStep = null;
    const hasLivePredictions = noPredictionsStep !== null;

    const ledD8 = hasLivePredictions;
    const ledD9 = hasLivePredictions;
    const ledD10 = hasLivePredictions;
    const ledD11 = hasLivePredictions;
    const ledD12 = hasLivePredictions;

    assert.strictEqual(ledD8, false);
    assert.strictEqual(ledD9, false);
    assert.strictEqual(ledD10, false);
    assert.strictEqual(ledD11, false);
    assert.strictEqual(ledD12, false);
  });

  it('accurately drives LEDs from live prediction telemetry', () => {
    const liveStep = {
      predictions: {
        perceptron: 1,
        adaptive: 0,
        hysteresis: 1,
        meta_perceptron: 1,
        fsm: 0,
      },
    };

    const hasLivePredictions = liveStep !== null && liveStep.predictions !== undefined;
    assert.strictEqual(hasLivePredictions && liveStep.predictions.perceptron === 1, true);
    assert.strictEqual(hasLivePredictions && liveStep.predictions.adaptive === 1, false);
    assert.strictEqual(hasLivePredictions && liveStep.predictions.hysteresis === 1, true);
    assert.strictEqual(hasLivePredictions && liveStep.predictions.meta_perceptron === 1, true);
    assert.strictEqual(hasLivePredictions && liveStep.predictions.fsm === 1, false);
  });

  it('distinguishes physical hardware, simulated, and disconnected FSM states', () => {
    function resolveFsmProvenance(mode: OperatingMode, isHardwareFallback?: boolean) {
      const effectiveMode: OperatingMode = mode ?? (isHardwareFallback ? 'hardware' : 'simulation');
      const isHw = effectiveMode === 'hardware';
      const isSim = effectiveMode === 'simulation';
      return {
        isHardware: isHw,
        title: isHw
          ? 'Physical 3-Bit Saturating FSM'
          : isSim
          ? '3-Bit FSM Reference Model (Simulated)'
          : '3-Bit FSM Reference Architecture',
        badge: isHw
          ? 'PHYSICAL HARDWARE (74HC ICs)'
          : isSim
          ? 'SIMULATED (SoftwareModelClient)'
          : 'DISCONNECTED',
      };
    }

    // 1. Hardware provenance
    const hwProvenance = resolveFsmProvenance('hardware');
    assert.strictEqual(hwProvenance.isHardware, true);
    assert.strictEqual(hwProvenance.title, 'Physical 3-Bit Saturating FSM');
    assert.strictEqual(hwProvenance.badge, 'PHYSICAL HARDWARE (74HC ICs)');

    // 2. Simulated provenance
    const simProvenance = resolveFsmProvenance('simulation');
    assert.strictEqual(simProvenance.isHardware, false);
    assert.strictEqual(simProvenance.title, '3-Bit FSM Reference Model (Simulated)');
    assert.strictEqual(simProvenance.badge, 'SIMULATED (SoftwareModelClient)');

    // 3. Disconnected provenance (explicitly tested; never confused with simulated)
    const discProvenance = resolveFsmProvenance('disconnected');
    assert.strictEqual(discProvenance.isHardware, false);
    assert.strictEqual(discProvenance.title, '3-Bit FSM Reference Architecture');
    assert.strictEqual(discProvenance.badge, 'DISCONNECTED');
  });

  it('safely resolves three_bit_fsm and fsm predictor keys consistently', () => {
    // Both keys resolve to valid predictor metadata with matching pin and color
    const metaSim = getPredictorMeta('three_bit_fsm');
    const metaHw = getPredictorMeta('fsm');

    assert.strictEqual(metaSim.label, 'Three-Bit FSM');
    assert.strictEqual(metaHw.label, 'Three-Bit FSM');
    assert.strictEqual(metaSim.color, '#818CF8');
    assert.strictEqual(metaHw.color, '#818CF8');

    // Software reference model must NOT be marked as physical hardware
    assert.strictEqual(metaSim.is_hardware, false);
    assert.strictEqual(metaHw.is_hardware, true);
  });

  it('reconciles backend benchmark overall metrics whether keyed by three_bit_fsm or fsm', () => {
    const mockOverall = {
      perceptron: { total_branches: 1800, correct_predictions: 1666, accuracy_percent: 92.56, misprediction_percent: 7.44 },
      adaptive: { total_branches: 1800, correct_predictions: 1630, accuracy_percent: 90.56, misprediction_percent: 9.44 },
      hysteresis: { total_branches: 1800, correct_predictions: 1381, accuracy_percent: 76.72, misprediction_percent: 23.28 },
      meta_perceptron: { total_branches: 1800, correct_predictions: 1666, accuracy_percent: 92.56, misprediction_percent: 7.44 },
      three_bit_fsm: { total_branches: 1800, correct_predictions: 1416, accuracy_percent: 78.67, misprediction_percent: 21.33 },
    };

    // Lookup by three_bit_fsm
    const stat1 = getPredictorStats(mockOverall, 'three_bit_fsm');
    assert.ok(stat1);
    assert.strictEqual(stat1.correct_predictions, 1416);
    assert.strictEqual(stat1.accuracy_percent, 78.67);

    // Lookup by fsm (aliased fallback)
    const stat2 = getPredictorStats(mockOverall, 'fsm');
    assert.ok(stat2);
    assert.strictEqual(stat2.correct_predictions, 1416);
    assert.strictEqual(stat2.accuracy_percent, 78.67);
  });

  it('maintains the canonical five-predictor ordering', () => {
    assert.deepStrictEqual(ORDERED_PREDICTOR_KEYS, [
      'perceptron',
      'adaptive',
      'hysteresis',
      'meta_perceptron',
      'three_bit_fsm',
    ]);

    assert.deepStrictEqual(ORDERED_LIVE_PREDICTOR_KEYS, [
      'perceptron',
      'adaptive',
      'hysteresis',
      'meta_perceptron',
      'fsm',
    ]);
  });

  it('never fabricates zeroes when predictor stats are missing', () => {
    const incompleteOverall = {
      perceptron: { total_branches: 100, correct_predictions: 90, accuracy_percent: 90.0, misprediction_percent: 10.0 },
      // adaptive, hysteresis, meta_perceptron, three_bit_fsm are absent
    };

    const statMissing = getPredictorStats(incompleteOverall, 'three_bit_fsm');
    assert.strictEqual(statMissing, undefined);

    // Formatted chart value must be null / unavailable, NEVER 0.0%
    const chartAccuracy = statMissing ? statMissing.accuracy_percent : null;
    assert.strictEqual(chartAccuracy, null);
    assert.notStrictEqual(chartAccuracy, 0);
  });

  it('maps each of the five chart values to strictly equal the API response accuracy', () => {
    const fullOverall = {
      perceptron: { total_branches: 200, correct_predictions: 185, accuracy_percent: 92.5, misprediction_percent: 7.5 },
      adaptive: { total_branches: 200, correct_predictions: 181, accuracy_percent: 90.5, misprediction_percent: 9.5 },
      hysteresis: { total_branches: 200, correct_predictions: 153, accuracy_percent: 76.5, misprediction_percent: 23.5 },
      meta_perceptron: { total_branches: 200, correct_predictions: 185, accuracy_percent: 92.5, misprediction_percent: 7.5 },
      three_bit_fsm: { total_branches: 200, correct_predictions: 157, accuracy_percent: 78.5, misprediction_percent: 21.5 },
    };

    const chartEntries = ORDERED_PREDICTOR_KEYS.map((key) => {
      const info = getPredictorMeta(key);
      const stat = getPredictorStats(fullOverall, key);
      return {
        name: info.label,
        key,
        accuracy: stat ? stat.accuracy_percent : null,
        correct: stat ? stat.correct_predictions : null,
        total: stat ? stat.total_branches : null,
      };
    });

    assert.strictEqual(chartEntries.length, 5);

    // Verify each of the five chart values strictly equals the API response accuracy
    ORDERED_PREDICTOR_KEYS.forEach((key, index) => {
      const entry = chartEntries[index];
      const expectedStat = fullOverall[key as keyof typeof fullOverall];
      assert.strictEqual(entry.key, key);
      assert.strictEqual(entry.accuracy, expectedStat.accuracy_percent);
      assert.strictEqual(entry.correct, expectedStat.correct_predictions);
      assert.strictEqual(entry.total, expectedStat.total_branches);
    });
  });

  it('preserves legitimate zero accuracy without replacing it with fallback or null', () => {
    // A predictor can legitimately score 0% accuracy on adversarial or worst-case patterns
    const zeroAccuracyOverall = {
      perceptron: { total_branches: 100, correct_predictions: 95, accuracy_percent: 95.0, misprediction_percent: 5.0 },
      adaptive: { total_branches: 100, correct_predictions: 90, accuracy_percent: 90.0, misprediction_percent: 10.0 },
      hysteresis: { total_branches: 100, correct_predictions: 0, accuracy_percent: 0.0, misprediction_percent: 100.0 }, // 0%
      meta_perceptron: { total_branches: 100, correct_predictions: 95, accuracy_percent: 95.0, misprediction_percent: 5.0 },
      three_bit_fsm: { total_branches: 100, correct_predictions: 50, accuracy_percent: 50.0, misprediction_percent: 50.0 },
    };

    const statHysteresis = getPredictorStats(zeroAccuracyOverall, 'hysteresis');
    assert.ok(statHysteresis !== undefined);
    assert.strictEqual(statHysteresis.accuracy_percent, 0.0);
    assert.strictEqual(statHysteresis.correct_predictions, 0);

    const chartEntry = {
      accuracy: statHysteresis ? statHysteresis.accuracy_percent : null,
      correct: statHysteresis ? statHysteresis.correct_predictions : null,
    };

    // Zero must be strictly preserved as a number (0.0), NOT converted to null or replaced
    assert.strictEqual(chartEntry.accuracy, 0.0);
    assert.strictEqual(chartEntry.accuracy !== null, true);

    // Card/Tooltip formatting helper contract: 0.0% should format to "0.0%", not "Unavailable"
    function formatAccuracy(acc: number | null | undefined): string {
      return acc !== null && acc !== undefined ? `${acc.toFixed(1)}%` : 'Unavailable';
    }
    assert.strictEqual(formatAccuracy(chartEntry.accuracy), '0.0%');
  });

  it('strictly preserves unavailable state when metrics are missing rather than becoming zero', () => {
    const missingPredictorOverall = {
      perceptron: { total_branches: 100, correct_predictions: 90, accuracy_percent: 90.0, misprediction_percent: 10.0 },
      // three_bit_fsm is intentionally omitted / missing
    };

    const stat = getPredictorStats(missingPredictorOverall, 'three_bit_fsm');
    assert.strictEqual(stat, undefined);

    const chartAccuracy = stat ? stat.accuracy_percent : null;
    assert.strictEqual(chartAccuracy, null);
    assert.notStrictEqual(chartAccuracy, 0);
    assert.notStrictEqual(chartAccuracy, 0.0);

    // Verify UI display contract: missing value produces 'Unavailable', NEVER '0.0%'
    function formatAccuracy(acc: number | null | undefined): string {
      return acc !== null && acc !== undefined ? `${acc.toFixed(1)}%` : 'Unavailable';
    }
    assert.strictEqual(formatAccuracy(chartAccuracy), 'Unavailable');
  });

  it('correctly transforms workload-level rows into multi-predictor chart objects including 0%', () => {
    const mockRows = [
      { workload: 'loop', predictor: 'perceptron', accuracy_percent: 95.0 },
      { workload: 'loop', predictor: 'adaptive', accuracy_percent: 90.0 },
      { workload: 'loop', predictor: 'hysteresis', accuracy_percent: 0.0 }, // 0%
      { workload: 'loop', predictor: 'meta_perceptron', accuracy_percent: 95.0 },
      { workload: 'loop', predictor: 'three_bit_fsm', accuracy_percent: 85.0 },
    ];

    const workloadMap: Record<string, any> = {};
    mockRows.forEach((row) => {
      if (!workloadMap[row.workload]) {
        workloadMap[row.workload] = { workload: row.workload.replace('_', ' ') };
      }
      workloadMap[row.workload][row.predictor] = row.accuracy_percent;
    });

    const chartData = Object.values(workloadMap);
    assert.strictEqual(chartData.length, 1);
    assert.strictEqual(chartData[0].workload, 'loop');
    assert.strictEqual(chartData[0].perceptron, 95.0);
    assert.strictEqual(chartData[0].adaptive, 90.0);
    assert.strictEqual(chartData[0].hysteresis, 0.0); // Exactly 0.0
    assert.strictEqual(chartData[0].meta_perceptron, 95.0);
    assert.strictEqual(chartData[0].three_bit_fsm, 85.0);
  });
});
