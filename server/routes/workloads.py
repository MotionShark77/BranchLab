"""Workload discovery and trace generation endpoints."""

from typing import List
from fastapi import APIRouter, HTTPException, status
from backend.comparison import WORKLOAD_DESCRIPTIONS, build_workloads
from backend.workloads import (
    alternating_workload,
    always_not_taken_workload,
    always_taken_workload,
    loop_workload,
    mostly_not_taken_workload,
    mostly_taken_workload,
    nested_loop_workload,
    random_workload,
    repeating_pattern_workload,
)
from server.schemas import (
    WorkloadInfo,
    WorkloadListResponse,
    WorkloadPreviewRequest,
    WorkloadPreviewResponse,
)

router = APIRouter(prefix="/workloads", tags=["Workloads"])

# Format ID into clean Title
def _format_name(key: str) -> str:
    return key.replace("_", " ").title()


@router.get(
    "",
    response_model=WorkloadListResponse,
    summary="List available workloads",
    description="Returns metadata and descriptions for all supported synthetic branch workloads.",
)
async def list_workloads() -> WorkloadListResponse:
    workload_list: List[WorkloadInfo] = []
    for wid, desc in WORKLOAD_DESCRIPTIONS.items():
        workload_list.append(
            WorkloadInfo(
                id=wid,
                name=_format_name(wid),
                description=desc,
                default_length=20,
            )
        )
    # Also add nested_loop which is used in hardware experiments
    if "nested_loop" not in [w.id for w in workload_list]:
        workload_list.append(
            WorkloadInfo(
                id="nested_loop",
                name="Nested Loop",
                description="Outer loop executing 3 times with inner loop branches.",
                default_length=15,
            )
        )

    return WorkloadListResponse(workloads=workload_list, count=len(workload_list))


@router.post(
    "/preview",
    response_model=WorkloadPreviewResponse,
    summary="Generate and preview branch trace",
    description="Generates a sequence of Taken (1) and Not Taken (0) branch outcomes for inspection.",
)
async def preview_workload(req: WorkloadPreviewRequest) -> WorkloadPreviewResponse:
    wid = req.workload_id.lower().strip()
    length = req.length
    seed = req.seed

    try:
        if wid == "nested_loop":
            # 3 outer iterations, calculate inner iterations
            inner = max(2, length // 3)
            trace = nested_loop_workload(3, inner)[:length]
        elif length >= 8 and wid in WORKLOAD_DESCRIPTIONS:
            workloads = build_workloads(length=length, seed=seed)
            trace = workloads[wid]
        else:
            # Fallback generators for small lengths (< 8)
            if wid == "always_taken":
                trace = always_taken_workload(length)
            elif wid == "always_not_taken":
                trace = always_not_taken_workload(length)
            elif wid == "alternating":
                trace = alternating_workload(length)
            elif wid == "mostly_taken":
                trace = mostly_taken_workload(length)
            elif wid == "mostly_not_taken":
                trace = mostly_not_taken_workload(length)
            elif wid == "loop":
                body = loop_workload(min(8, length))
                trace = (body * (length // len(body) + 1))[:length]
            elif wid == "random":
                trace = random_workload(length, seed, 0.5)
            elif wid == "biased_random":
                trace = random_workload(length, seed + 1, 0.9)
            elif wid == "repeating_mixed":
                trace = repeating_pattern_workload(length)
            else:
                raise ValueError(f"Unknown workload ID {wid!r}")

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to generate trace for workload {wid!r}: {exc}",
        ) from exc

    taken_count = sum(trace)
    not_taken_count = len(trace) - taken_count
    ratio = (100.0 * taken_count / len(trace)) if trace else 0.0

    return WorkloadPreviewResponse(
        workload_id=wid,
        length=len(trace),
        trace=trace,
        trace_string="".join(str(b) for b in trace),
        taken_count=taken_count,
        not_taken_count=not_taken_count,
        taken_ratio_percent=round(ratio, 2),
    )
