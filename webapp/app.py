"""Interactive MakerQueue demo.

    uvicorn webapp.app:app --reload      then open http://127.0.0.1:8000
"""
from __future__ import annotations

import random
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from makerqueue import (Job, Outage, apply_outage, draw_durations, edf, execute, fcfs,
                        failure_risk, metrics, nominal_durations, schedule)
from makerqueue.sample_data import JOBS, OUTAGE, PRINTERS

INDEX = Path(__file__).parent / "static" / "index.html"
SOLVER_SECONDS = 5.0

app = FastAPI(title="MakerQueue")


class JobIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    owner: str = Field("", max_length=60)
    hours: float = Field(gt=0, le=72)
    deadline: float = Field(gt=0, le=500)
    material: Literal["PLA", "PETG", "TPU"] = "PLA"


class OutageIn(BaseModel):
    printer: str
    at: float = Field(ge=0, le=200)
    duration: float = Field(gt=0, le=100)


class CompareIn(BaseModel):
    jobs: list[JobIn] = Field(min_length=1, max_length=30)
    outage: OutageIn | None = None
    trials: int = Field(200, ge=1, le=1000)
    seed: int = 42


def _makerqueue(jobs, printers, busy=None, now=0):
    return schedule(jobs, printers, busy, now, time_limit=SOLVER_SECONDS)


STRATEGIES = [
    ("fcfs", "First come, first served", fcfs),
    ("edf", "Earliest deadline first", edf),
    ("makerqueue", "MakerQueue (CP-SAT)", _makerqueue),
]


@app.get("/")
def index():
    return FileResponse(INDEX)


@app.get("/api/sample")
def sample():
    return {
        "printers": [{"name": p.name, "materials": sorted(p.materials)} for p in PRINTERS],
        "jobs": [{"name": j.name, "owner": j.owner, "hours": j.hours,
                  "deadline": j.deadline, "material": j.material} for j in JOBS],
        "outage": {"printer": OUTAGE.printer, "at": OUTAGE.at, "duration": OUTAGE.duration},
    }


@app.post("/api/compare")
def compare(req: CompareIn):
    jobs = [Job(j.name.strip(), j.owner, j.hours, j.deadline, j.material) for j in req.jobs]
    if len({j.name for j in jobs}) != len(jobs):
        raise HTTPException(400, "Job names must be unique.")
    outage = None
    if req.outage:
        if req.outage.printer not in {p.name for p in PRINTERS}:
            raise HTTPException(400, f"Unknown printer {req.outage.printer!r}.")
        outage = Outage(req.outage.printer, req.outage.at, req.outage.duration)

    index = {j.name: i for i, j in enumerate(jobs)}
    rng = random.Random(req.seed)
    days = [draw_durations(jobs, rng) for _ in range(req.trials)]   # same random days for all

    def run_dict(r):
        return {"job": index[r.job.name], "name": r.job.name, "printer": r.printer,
                "start": r.start / 60, "end": r.end / 60, "deadline": r.job.deadline,
                "late": r.late_minutes > 1e-9, "risk": round(failure_risk(r.job), 3)}

    out = []
    try:
        for key, label, planner in STRATEGIES:
            slots = planner(jobs, PRINTERS)
            if outage:
                slots = apply_outage(slots, outage, jobs, PRINTERS, planner)
            clean_runs = execute(slots, nominal_durations(jobs), outage)
            ms = [metrics(execute(slots, d, outage)) for d in days]
            out.append({
                "key": key, "label": label,
                "runs": [run_dict(r) for r in sorted(clean_runs, key=lambda r: r.start)],
                "clean": metrics(clean_runs),
                "simulated": {k: sum(m[k] for m in ms) / len(ms) for k in ms[0]},
            })
    except ValueError as e:                      # e.g. no printer supports a material
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(500, str(e))
    return {"trials": req.trials, "outage": req.outage, "strategies": out}
