"""Execute a plan against (simulated) real prints and score it."""
from __future__ import annotations

import random
from collections import defaultdict

from .models import Job, Outage, Run, Slot
from .risk import actual_minutes


def nominal_durations(jobs: list[Job]) -> dict[str, float]:
    """Everything prints perfectly, first time."""
    return {j.name: j.hours * 60 for j in jobs}


def draw_durations(jobs: list[Job], rng: random.Random) -> dict[str, float]:
    """One random day: some prints fail and are redone. Shared by both strategies."""
    return {j.name: actual_minutes(j, rng) for j in jobs}


def execute(slots: list[Slot], durations: dict[str, float], outage: Outage | None = None) -> list[Run]:
    """Run each printer's jobs in planned order. A job never starts before its
    planned start, its submit time, or the end of the previous job on that
    printer, so a failed print pushes everything behind it later."""
    lanes = defaultdict(list)
    for s in slots:
        lanes[s.printer].append(s)

    runs: list[Run] = []
    for printer, lane in lanes.items():
        clock = 0.0
        for s in sorted(lane, key=lambda x: x.start):
            dur = durations[s.job.name]
            start = max(s.start, s.job.release * 60, clock)
            if outage and outage.printer == printer:
                if start < outage.end_min and start + dur > outage.start_min:
                    start = max(start, outage.end_min)   # wait for the repair
            clock = start + dur
            runs.append(Run(s.job, printer, start, clock))
    return runs


def metrics(runs: list[Run]) -> dict[str, float]:
    n = len(runs)
    return {
        "missed": sum(1 for r in runs if r.late_minutes > 1e-9),
        "late_h": sum(r.late_minutes for r in runs) / 60,
        "wait_h": sum(r.start - r.job.release * 60 for r in runs) / n / 60,
        "makespan_h": max(r.end for r in runs) / 60,
    }
