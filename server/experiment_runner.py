"""Live Experiment Runner and State Controller for WebSocket Streaming.

Coordinates interactive branch-by-branch execution across the five predictors
(Perceptron, Adaptive, Hysteresis, Meta-Perceptron, ThreeBitFSM) in either
physical hardware mode or software simulation mode.

Strict architectural guarantees:
1. Prediction-before-update order maintained at every branch.
2. Hardware and software models receive the exact same outcome sequence.
3. Telemetry is explicitly tagged as physical or simulated.
4. Safe cancellation on client disconnect or stop command.
5. No blocking of the asyncio event loop (serial operations run via asyncio.to_thread).
"""

import asyncio
from typing import Any, Callable, Coroutine, Dict, List, Optional
from backend.three_bit_fsm import ThreeBitFSM
from hardware.software_model import make_predictor
from server.hardware_manager import HardwareManager, OperatingMode


class LiveExperimentController:
    """Manages the interactive lifecycle of a running branch experiment."""

    def __init__(self, manager: HardwareManager):
        self.manager = manager
        self.workload_id: str = "custom"
        self.outcomes: List[int] = []
        self.index: int = 0
        self.delay: float = 0.5
        self.is_running: bool = False
        self.is_paused: bool = False
        self.is_cancelled: bool = False

        # Predictor instances (created fresh per experiment)
        self.pred_perceptron = None
        self.pred_adaptive = None
        self.pred_hysteresis = None
        self.pred_meta = None

        self.errors: Dict[str, int] = {}
        self.records: List[Dict[str, Any]] = []

        # Async coordination primitives
        self._pause_event = asyncio.Event()
        self._step_trigger = asyncio.Event()

    def is_active(self) -> bool:
        return self.is_running and not self.is_cancelled

    async def setup(
        self,
        outcomes: List[int],
        workload_id: str = "custom",
        delay: float = 0.5,
    ) -> Dict[str, Any]:
        """Initialize experiment state and fresh predictors."""
        if not outcomes:
            raise ValueError("Branch outcome trace cannot be empty.")

        self.workload_id = workload_id
        self.outcomes = list(outcomes)
        self.index = 0
        self.delay = max(0.0, float(delay))
        self.is_running = True
        self.is_paused = False
        self.is_cancelled = False
        self.records.clear()

        # Instantiate fresh software predictors
        self.pred_perceptron = make_predictor("perceptron")
        self.pred_adaptive = make_predictor("adaptive")
        self.pred_hysteresis = make_predictor("hysteresis")
        self.pred_meta = make_predictor("meta_perceptron")

        self.errors = {
            "perceptron": 0,
            "adaptive": 0,
            "hysteresis": 0,
            "meta_perceptron": 0,
            "fsm": 0,
        }

        # Reset the client to three_bit_fsm mode
        client = self.manager.client
        if client is None:
            raise RuntimeError("No active device or simulation client initialized.")

        # Non-blocking client reset
        await asyncio.to_thread(client.reset, "three_bit_fsm")

        self._pause_event.set()  # Not paused initially
        self._step_trigger.clear()

        # Initial FSM state bits
        init_state_bits = "100"
        init_state_name = ThreeBitFSM.VALID_STATES.get((1, 0, 0), "Weakly Not Taken")

        return {
            "type": "EXPERIMENT_INIT",
            "workload_id": self.workload_id,
            "total_branches": len(self.outcomes),
            "delay": self.delay,
            "mode": self.manager.mode.value,
            "is_simulated": self.manager.is_simulated,
            "initial_fsm_state": {
                "integer": 4,
                "bits": init_state_bits,
                "name": init_state_name,
            },
            "telemetry_notice": (
                "SOFTWARE SIMULATION: Telemetry produced by Python reference models."
                if self.manager.is_simulated
                else f"PHYSICAL HARDWARE: Real-time measurements from Arduino Uno ({self.manager._port})."
            ),
        }

    async def execute_step(self) -> Optional[Dict[str, Any]]:
        """Advance exactly one branch following the strict prediction-before-update sequence."""
        if self.index >= len(self.outcomes) or self.is_cancelled:
            return None

        actual = self.outcomes[self.index]
        client = self.manager.client
        if client is None:
            raise RuntimeError("Client disconnected during experiment.")

        # 1. Prediction Phase: read all 4 software predictions before any update
        p_perc = self.pred_perceptron.prediction
        p_adap = self.pred_adaptive.prediction
        p_hyst = self.pred_hysteresis.prediction
        p_meta = self.pred_meta.prediction

        # 2. Hardware / Simulation LED Handshake:
        # Sends 4 software predictions; client reads physical pin t2 (or software model)
        leds_result = await asyncio.to_thread(
            client.leds, p_perc, p_adap, p_hyst, p_meta
        )
        p_fsm = leds_result["fsm_pred"]
        fsm_before = leds_result["fsm_state"]

        # 3. Update Phase: clock the physical FSM (or model)
        update_result = await asyncio.to_thread(client.update, actual)
        fsm_after = update_result["state"]

        # 4. Software Update Phase: update the 4 software models with actual outcome
        self.pred_perceptron.update(actual)
        self.pred_adaptive.update(actual)
        self.pred_hysteresis.update(actual)
        self.pred_meta.update(actual)

        # 5. Accuracy & Error Tracking
        preds = {
            "perceptron": p_perc,
            "adaptive": p_adap,
            "hysteresis": p_hyst,
            "meta_perceptron": p_meta,
            "fsm": p_fsm,
        }
        step_results = {}
        for name, pred in preds.items():
            hit = (pred == actual)
            step_results[name] = hit
            if not hit:
                self.errors[name] += 1

        processed = self.index + 1
        accuracy = {
            name: round(100.0 * (processed - errs) / processed, 2)
            for name, errs in self.errors.items()
        }

        # Format FSM state representations
        bits_before = format(fsm_before, "03b") if isinstance(fsm_before, int) else "---"
        bits_after = format(fsm_after, "03b") if isinstance(fsm_after, int) else "---"
        state_tuple = (
            int(bits_after[0]), int(bits_after[1]), int(bits_after[2])
        ) if len(bits_after) == 3 and bits_after.isdigit() else None
        state_name = ThreeBitFSM.VALID_STATES.get(state_tuple, "Unknown State") if state_tuple else "Unknown"

        step_event = {
            "type": "BRANCH_STEP",
            "index": self.index,
            "total": len(self.outcomes),
            "actual": actual,
            "predictions": preds,
            "results": step_results,
            "fsm_state_before": {
                "integer": fsm_before,
                "bits": bits_before,
            },
            "fsm_state_after": {
                "integer": fsm_after,
                "bits": bits_after,
                "name": state_name,
            },
            "errors": dict(self.errors),
            "accuracy": accuracy,
            "progress_percent": round(100.0 * processed / len(self.outcomes), 1),
            "mode": self.manager.mode.value,
            "is_simulated": self.manager.is_simulated,
        }

        self.records.append(step_event)
        self.index += 1
        return step_event

    def pause(self):
        """Pause continuous execution."""
        self.is_paused = True
        self._pause_event.clear()

    def resume(self):
        """Resume continuous execution."""
        self.is_paused = False
        self._pause_event.set()

    def trigger_single_step(self):
        """Trigger one single step while paused."""
        self._step_trigger.set()

    def set_delay(self, seconds: float):
        """Dynamically update delay per branch."""
        self.delay = max(0.0, float(seconds))

    def stop(self):
        """Stop and cancel the experiment safely."""
        self.is_cancelled = True
        self.is_running = False
        self._pause_event.set()  # Unblock loop to exit immediately
        self._step_trigger.set()

    async def run_loop(self, emit: Callable[[Dict[str, Any]], Coroutine]):
        """Main execution loop that streams events until completion or cancellation."""
        try:
            while self.index < len(self.outcomes) and not self.is_cancelled:
                # If paused, wait until either resumed or a single step is triggered
                if self.is_paused:
                    # Wait for resume or single step trigger
                    step_waiter = asyncio.create_task(self._step_trigger.wait())
                    pause_waiter = asyncio.create_task(self._pause_event.wait())
                    done, pending = await asyncio.wait(
                        [step_waiter, pause_waiter],
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    for task in pending:
                        task.cancel()

                    if self.is_cancelled:
                        break

                    if step_waiter in done:
                        self._step_trigger.clear()
                        # Execute single step while remaining paused
                        event = await self.execute_step()
                        if event:
                            await emit(event)
                        continue

                # Normal continuous execution step
                event = await self.execute_step()
                if event:
                    await emit(event)

                if self.index >= len(self.outcomes) or self.is_cancelled:
                    break

                # Inter-branch delay
                if self.delay > 0:
                    await asyncio.sleep(self.delay)

            # Completion handling
            if self.is_cancelled:
                await emit({
                    "type": "EXPERIMENT_STOPPED",
                    "processed": self.index,
                    "total": len(self.outcomes),
                })
            else:
                total = len(self.outcomes)
                final_accuracy = {
                    name: round(100.0 * (total - errs) / total, 2) if total else 0.0
                    for name, errs in self.errors.items()
                }
                await emit({
                    "type": "EXPERIMENT_COMPLETE",
                    "total_branches": total,
                    "errors": dict(self.errors),
                    "final_accuracy": final_accuracy,
                    "mode": self.manager.mode.value,
                    "is_simulated": self.manager.is_simulated,
                })

        finally:
            self.is_running = False
            self.manager._is_busy = False
