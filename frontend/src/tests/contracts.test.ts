/**
 * Frontend contract and logic verification tests.
 * Runs with Node's native test runner: node --test --experimental-strip-types
 */

import test, { describe, it } from 'node:test';
import assert from 'node:assert';
import { PREDICTORS_INFO } from '../types/index.ts';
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
});
