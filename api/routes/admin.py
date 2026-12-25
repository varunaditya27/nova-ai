"""The upkeep Nova does in the background: when each job last ran, and running one now."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_state
from api.schemas import JobRunOut, JobStatusOut
from background.jobs import JOBS, run_job

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/jobs", response_model=list[JobStatusOut])
def jobs(state=Depends(get_state)):
    out = []
    for name, job in JOBS.items():
        last = state.jobs.last(name)
        out.append(JobStatusOut(job=name, every_minutes=int(job.every.total_seconds() // 60),
                                last_run=last[0].isoformat() if last else None, last_result=last[1] if last else {}))
    return out


@router.post("/jobs/{name}", response_model=JobRunOut)
def run_now(name: str, state=Depends(get_state)):
    if name not in JOBS:
        raise HTTPException(status_code=404, detail=f"unknown job '{name}'")
    return JobRunOut(job=name, result=run_job(state, name))
