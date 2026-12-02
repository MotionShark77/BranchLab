"""Comparative benchmark execution and result management endpoints."""

import asyncio
from datetime import datetime
import json
from pathlib import Path
import random
import re
import secrets
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from backend.comparison import (
    FINAL_PREDICTORS,
    export_csv,
    export_json,
    make_run_directory,
    overall_summary,
    run_comparison,
)
from backend.plots import save_all_plots
from server.hardware_manager import manager
from server.schemas import (
    BenchmarkDetailResponse,
    BenchmarkListResponse,
    BenchmarkRunRequest,
    BenchmarkRunResponse,
    BenchmarkSummaryItem,
)

router = APIRouter(prefix="/benchmark", tags=["Benchmark"])

BASE_RESULTS_DIR = Path("results/comparison")
RUN_ID_REGEX = re.compile(r"^run_[a-zA-Z0-9_]+$")


def _validate_run_id(run_id: str) -> Path:
    """Validate run_id against directory traversal attacks."""
    if not RUN_ID_REGEX.match(run_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run ID format.",
        )
    run_dir = (BASE_RESULTS_DIR / run_id).resolve()
    base_resolved = BASE_RESULTS_DIR.resolve()

    if not run_dir.is_relative_to(base_resolved) or not run_dir.is_dir():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Benchmark run {run_id!r} not found.",
        )
    return run_dir


@router.post(
    "/run",
    response_model=BenchmarkRunResponse,
    summary="Execute comparative benchmark",
    description=(
        "Executes a multi-predictor comparative benchmark across selected workloads and trace length. "
        "Reuses backend.comparison without modifying predictor algorithms. Generates CSV, JSON, and charts."
    ),
)
async def run_benchmark(req: BenchmarkRunRequest) -> BenchmarkRunResponse:
    # Concurrency protection
    async with manager._lock:
        if manager._is_busy:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot start benchmark: another experiment or benchmark is currently in progress.",
            )
        manager._is_busy = True

    try:
        predictors = req.predictors or list(FINAL_PREDICTORS)
        workloads = req.workloads
        length = req.length
        seed = req.seed if req.seed is not None else (secrets.randbelow(999_999) + 1)
        timing = req.timing
        generate_plots = req.generate_plots

        def _execute_sync() -> Dict[str, Any]:
            # Run simulation comparison
            results = run_comparison(
                predictors=predictors,
                workloads=workloads,
                length=length,
                seed=seed,
                timing=timing,
            )

            # Create non-colliding timestamped run directory
            run_dir = make_run_directory(base=str(BASE_RESULTS_DIR))

            # Export CSV and JSON
            csv_path = export_csv(results, run_dir / "comparison_results.csv")
            json_path = export_json(results, run_dir / "comparison_results.json")

            output_files = {
                "csv": str(csv_path),
                "json": str(json_path),
            }

            # Generate PNG charts if requested
            if generate_plots:
                chart_paths = save_all_plots(results, run_dir)
                for p in chart_paths:
                    output_files[p.stem] = str(p)

            summary = overall_summary(results)

            return {
                "run_id": run_dir.name,
                "created_at": datetime.now().isoformat(),
                "length": length,
                "seed": seed,
                "predictors": [p for p in predictors],
                "workloads": results["metadata"]["workloads"],
                "overall_summary": summary,
                "output_files": output_files,
            }

        # Run CPU-bound simulation in thread pool
        data = await asyncio.to_thread(_execute_sync)

        return BenchmarkRunResponse(
            run_id=data["run_id"],
            status="completed",
            created_at=data["created_at"],
            length=data["length"],
            seed=data["seed"],
            predictors=data["predictors"],
            workloads=data["workloads"],
            overall_summary=data["overall_summary"],
            output_files=data["output_files"],
            message=f"Comparative benchmark run {data['run_id']} completed successfully.",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Benchmark execution failed: {exc}",
        ) from exc
    finally:
        async with manager._lock:
            manager._is_busy = False


@router.get(
    "/results",
    response_model=BenchmarkListResponse,
    summary="List completed benchmark runs",
    description="Scans results/comparison and returns a list of all historical benchmark runs.",
)
async def list_benchmark_results() -> BenchmarkListResponse:
    if not BASE_RESULTS_DIR.exists():
        return BenchmarkListResponse(runs=[], count=0)

    items: List[BenchmarkSummaryItem] = []

    for entry in sorted(BASE_RESULTS_DIR.iterdir(), reverse=True):
        if entry.is_dir() and entry.name.startswith("run_"):
            json_file = entry / "comparison_results.json"
            csv_file = entry / "comparison_results.csv"
            has_plots = (entry / "overall_accuracy.png").exists()

            if json_file.exists():
                try:
                    payload = json.loads(json_file.read_text(encoding="utf-8"))
                    meta = payload.get("metadata", {})
                    overall = payload.get("overall", {})
                    total_branches = None
                    if overall:
                        first_stat = next(iter(overall.values()), None)
                        if first_stat and isinstance(first_stat, dict) and "total_branches" in first_stat:
                            total_branches = first_stat["total_branches"]
                    if total_branches is None and meta.get("length") and meta.get("workloads"):
                        total_branches = meta["length"] * len(meta["workloads"])

                    items.append(
                        BenchmarkSummaryItem(
                            run_id=entry.name,
                            created_at=meta.get("generated_at"),
                            seed=meta.get("seed"),
                            predictors=meta.get("predictors", []),
                            workloads=meta.get("workloads", []),
                            length=meta.get("length"),
                            total_branches=total_branches,
                            has_csv=csv_file.exists(),
                            has_json=True,
                            has_plots=has_plots,
                            overall_summary=overall if overall else None,
                        )
                    )
                    continue
                except Exception:
                    pass

            # Fallback if json parsing failed or file missing
            items.append(
                BenchmarkSummaryItem(
                    run_id=entry.name,
                    created_at=None,
                    seed=None,
                    predictors=[],
                    workloads=[],
                    length=None,
                    total_branches=None,
                    has_csv=csv_file.exists(),
                    has_json=json_file.exists(),
                    has_plots=has_plots,
                    overall_summary=None,
                )
            )

    return BenchmarkListResponse(runs=items, count=len(items))


@router.get(
    "/results/{run_id}",
    response_model=BenchmarkDetailResponse,
    summary="Get detailed benchmark result",
    description="Loads comparison_results.json for the specified run ID.",
)
async def get_benchmark_result(run_id: str) -> BenchmarkDetailResponse:
    run_dir = _validate_run_id(run_id)
    json_path = run_dir / "comparison_results.json"

    if not json_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id!r} has no comparison_results.json",
        )

    try:
        content = json.loads(json_path.read_text(encoding="utf-8"))
        return BenchmarkDetailResponse(
            run_id=run_id,
            metadata=content.get("metadata", {}),
            overall=content.get("overall", {}),
            workloads=content.get("workloads", {}),
            rows=content.get("rows", []),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read benchmark results: {exc}",
        ) from exc


@router.get(
    "/export/{run_id}/{fmt}",
    summary="Export benchmark results file",
    description="Downloads the raw CSV or JSON results file for a completed benchmark run.",
)
async def export_benchmark_file(run_id: str, fmt: str):
    run_dir = _validate_run_id(run_id)
    fmt = fmt.lower().strip()

    if fmt == "csv":
        target = run_dir / "comparison_results.csv"
        media_type = "text/csv"
        filename = f"{run_id}_comparison_results.csv"
    elif fmt == "json":
        target = run_dir / "comparison_results.json"
        media_type = "application/json"
        filename = f"{run_id}_comparison_results.json"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Export format must be 'csv' or 'json'.",
        )

    if not target.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Export file {target.name} not found for {run_id!r}.",
        )

    return FileResponse(
        path=target,
        media_type=media_type,
        filename=filename,
    )
