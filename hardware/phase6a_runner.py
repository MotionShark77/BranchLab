"""Phase 6A experiment runner: five predictors, live dashboard.

Examples (from the project root):
    python -m hardware.phase6a_runner --list-ports
    python -m hardware.phase6a_runner --port COM3 --workload loop --delay 0.6
    python -m hardware.phase6a_runner --simulate --workload alternating --length 30
"""

import argparse
import json
import time
from pathlib import Path

from backend.workloads import (
    alternating_workload,
    loop_workload,
    mostly_not_taken_workload,
    nested_loop_workload,
)
from hardware.dashboard import PREDICTORS, print_dashboard
from hardware.hardware_experiment import run_phase6a_experiment

WORKLOADS = {
    "loop":            loop_workload,
    "alternating":     alternating_workload,
    "mostly_not_taken": mostly_not_taken_workload,
    "nested_loop":     lambda length: nested_loop_workload(3, length),
}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "BranchLab Phase 6A: five-predictor LED experiment. "
            "Four software predictions are sent to Arduino; the fifth (FSM) "
            "is read from the physical t2 output."
        )
    )
    parser.add_argument(
        "--port", help="Serial port, e.g. COM3 or /dev/cu.usbmodemXXXX"
    )
    parser.add_argument(
        "--list-ports", action="store_true", help="List serial ports and exit"
    )
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Use the software model instead of an Arduino (no hardware needed)",
    )
    parser.add_argument(
        "--workload", choices=sorted(WORKLOADS), default="alternating"
    )
    parser.add_argument("--length", type=int, default=20)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument(
        "--delay",
        type=float,
        default=0.6,
        help="Seconds per branch (default 0.6; 0 = full speed)",
    )
    parser.add_argument(
        "--output", default="hardware/results_phase6a.json"
    )
    parser.add_argument(
        "--no-dashboard",
        action="store_true",
        help="Suppress the final dashboard (useful in non-TTY contexts)",
    )
    args = parser.parse_args(argv)
    if args.delay < 0:
        parser.error("--delay must not be negative")
    if not args.list_ports and not args.simulate and not args.port:
        parser.error("--port is required unless --simulate or --list-ports is used")
    return args


def main(argv=None):
    args = parse_args(argv)

    if args.list_ports:
        from hardware.serial_client import BranchLabSerialClient
        for port in BranchLabSerialClient.list_ports():
            print(f"{port['device']}  {port['description']}")
        return

    workload_fn = WORKLOADS[args.workload]
    outcomes = workload_fn(args.length) * args.repeat

    if args.simulate:
        from hardware.software_model import SoftwareModelClient
        client = SoftwareModelClient()
    else:
        from hardware.serial_client import BranchLabSerialClient
        client = BranchLabSerialClient(args.port)

    with client:
        print(client.ping())
        result = run_phase6a_experiment(client, outcomes, delay=args.delay)

    total  = result["total"]
    errors = result["errors"]
    accs   = result["accuracy"]

    summary = {k: v for k, v in result.items() if k != "records"}
    print(json.dumps(summary, indent=2))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    result["workload"]  = args.workload
    result["length"]    = args.length
    result["repeat"]    = args.repeat
    result["source"]    = "phase6a_experiment"
    if args.simulate:
        result["source"] = "software reference model (not a hardware measurement)"
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Detailed results saved to {output}")

    if not args.no_dashboard:
        stats: dict = {
            "total":    total,
            "errors":   errors,
            "accuracy": accs,
        }
        if result.get("records"):
            last = result["records"][-1]
            stats["branch_index"]   = last["index"]
            stats["total_branches"] = total
            stats["actual"]         = last["actual"]
            stats["fsm_state"]      = last.get("fsm_state_after")
            stats["current"] = {
                "perceptron":     last["perceptron"],
                "adaptive":       last["adaptive"],
                "hysteresis":     last["hysteresis"],
                "meta_perceptron": last["meta_perceptron"],
                "fsm":            last["fsm_prediction"],
            }
        print_dashboard(stats)


if __name__ == "__main__":
    main()
