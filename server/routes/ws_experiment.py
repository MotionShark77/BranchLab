"""WebSocket endpoint for live, interactive branch prediction experiments."""

import asyncio
import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.comparison import WORKLOAD_DESCRIPTIONS, build_workloads
from backend.workloads import nested_loop_workload
from server.experiment_runner import LiveExperimentController
from server.hardware_manager import OperatingMode, manager

router = APIRouter(tags=["WebSocket Experiment"])


def _resolve_trace(
    workload_id: str,
    length: int,
    seed: int = 12345,
    custom_trace: Optional[List[int]] = None,
) -> List[int]:
    """Resolve outcome list from workload parameters or custom trace."""
    if custom_trace is not None:
        if not custom_trace:
            raise ValueError("Custom trace cannot be empty.")
        if any(b not in (0, 1) or isinstance(b, bool) for b in custom_trace):
            raise ValueError("All outcomes in custom trace must be 0 or 1.")
        return list(custom_trace)

    wid = workload_id.lower().strip()
    if wid == "nested_loop":
        inner = max(2, length // 3)
        return nested_loop_workload(3, inner)[:length]

    if length >= 8 and wid in WORKLOAD_DESCRIPTIONS:
        traces = build_workloads(length=length, seed=seed)
        return traces[wid]

    # Fallback to standard workloads directly
    from backend.workloads import (
        alternating_workload,
        always_not_taken_workload,
        always_taken_workload,
        loop_workload,
        mostly_not_taken_workload,
        mostly_taken_workload,
        random_workload,
        repeating_pattern_workload,
    )

    if wid == "always_taken":
        return always_taken_workload(length)
    if wid == "always_not_taken":
        return always_not_taken_workload(length)
    if wid == "alternating":
        return alternating_workload(length)
    if wid == "mostly_taken":
        return mostly_taken_workload(length)
    if wid == "mostly_not_taken":
        return mostly_not_taken_workload(length)
    if wid == "loop":
        body = loop_workload(min(8, length))
        return (body * (length // len(body) + 1))[:length]
    if wid == "random":
        return random_workload(length, seed, 0.5)
    if wid == "biased_random":
        return random_workload(length, seed + 1, 0.9)
    if wid == "repeating_mixed":
        return repeating_pattern_workload(length)

    raise ValueError(f"Unknown workload ID {wid!r}")


@router.websocket("/ws/experiment")
async def websocket_experiment(websocket: WebSocket):
    """Bidirectional WebSocket for live branch prediction experiment control and streaming."""
    await websocket.accept()

    controller: Optional[LiveExperimentController] = None
    runner_task: Optional[asyncio.Task] = None

    async def emit(event: Dict[str, Any]):
        try:
            await websocket.send_text(json.dumps(event))
        except Exception:
            pass

    # Send initial connection event
    status = await manager.get_status()
    await emit({
        "type": "CONNECTED",
        "mode": status.mode.value,
        "is_simulated": status.is_simulated,
        "is_busy": status.is_busy,
        "telemetry_notice": status.telemetry_notice,
    })

    try:
        while True:
            raw_message = await websocket.receive_text()
            try:
                data = json.loads(raw_message)
            except json.JSONDecodeError:
                await emit({"type": "ERROR", "message": "Invalid JSON format."})
                continue

            command = data.get("command", "").upper().strip()

            if command == "START":
                # Check concurrency: ensure no other experiment is running
                if manager.is_busy or (controller and controller.is_active()):
                    await emit({
                        "type": "ERROR",
                        "message": "Cannot start experiment: another experiment or benchmark is currently in progress.",
                    })
                    continue

                # Check if client session is active; auto-init simulation if disconnected
                if manager.mode == OperatingMode.DISCONNECTED:
                    auto_init = data.get("auto_init_simulation", True)
                    if auto_init:
                        await manager.init_simulation("three_bit_fsm")
                    else:
                        await emit({
                            "type": "ERROR",
                            "message": "No active hardware or simulation session. Please initialize simulation or connect hardware.",
                        })
                        continue

                try:
                    workload_id = data.get("workload_id", "loop")
                    length = int(data.get("length", 20))
                    delay = float(data.get("delay", 0.5))
                    seed = int(data.get("seed", 12345))
                    custom_trace = data.get("custom_trace")

                    outcomes = _resolve_trace(workload_id, length, seed, custom_trace)
                    manager._is_busy = True

                    controller = LiveExperimentController(manager)
                    init_event = await controller.setup(outcomes, workload_id, delay)
                    await emit(init_event)

                    # Start non-blocking runner task
                    runner_task = asyncio.create_task(controller.run_loop(emit))

                except Exception as exc:
                    manager._is_busy = False
                    await emit({
                        "type": "ERROR",
                        "message": f"Failed to start experiment: {exc}",
                    })

            elif command == "PAUSE":
                if controller and controller.is_active():
                    controller.pause()
                    await emit({
                        "type": "EXPERIMENT_PAUSED",
                        "index": controller.index,
                        "total": len(controller.outcomes),
                    })
                else:
                    await emit({"type": "ERROR", "message": "No active experiment to pause."})

            elif command == "RESUME":
                if controller and controller.is_active():
                    controller.resume()
                    await emit({
                        "type": "EXPERIMENT_RESUMED",
                        "index": controller.index,
                        "total": len(controller.outcomes),
                    })
                else:
                    await emit({"type": "ERROR", "message": "No active experiment to resume."})

            elif command == "STEP":
                if controller and controller.is_active():
                    if controller.is_paused:
                        controller.trigger_single_step()
                    else:
                        # Pause continuous run and step once
                        controller.pause()
                        controller.trigger_single_step()
                else:
                    await emit({"type": "ERROR", "message": "No active experiment to step."})

            elif command == "SET_DELAY":
                try:
                    new_delay = float(data.get("delay", 0.5))
                    if controller:
                        controller.set_delay(new_delay)
                    await emit({"type": "DELAY_UPDATED", "delay": new_delay})
                except (ValueError, TypeError):
                    await emit({"type": "ERROR", "message": "Invalid delay value."})

            elif command == "STOP":
                if controller and controller.is_active():
                    controller.stop()
                    if runner_task and not runner_task.done():
                        try:
                            await asyncio.wait_for(runner_task, timeout=1.0)
                        except (asyncio.TimeoutError, asyncio.CancelledError):
                            pass
                    manager._is_busy = False
                else:
                    await emit({"type": "ERROR", "message": "No active experiment to stop."})

            elif command == "RESET":
                if controller and controller.is_active():
                    controller.stop()
                if runner_task and not runner_task.done():
                    runner_task.cancel()

                manager._is_busy = False
                if manager.client is not None:
                    await asyncio.to_thread(manager.client.reset, "three_bit_fsm")

                await emit({
                    "type": "EXPERIMENT_RESET",
                    "mode": manager.mode.value,
                    "is_simulated": manager.is_simulated,
                })

            else:
                await emit({
                    "type": "ERROR",
                    "message": f"Unknown command {command!r}.",
                })

    except WebSocketDisconnect:
        # Safe cleanup on client disconnect
        pass
    except Exception as exc:
        pass
    finally:
        # Guarantee that disconnecting does not leave hardware running indefinitely
        if controller and controller.is_active():
            controller.stop()
        if runner_task and not runner_task.done():
            runner_task.cancel()
        manager._is_busy = False
