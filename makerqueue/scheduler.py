"""MakerQueue scheduler: OR-Tools CP-SAT assigns jobs to printers and orders them.

Goal, in priority order:
  1. miss as few deadlines as possible
  2. then minimise total lateness
  3. then minimise average turnaround (finish time minus submit time)

Jobs are planned with their *expected* duration (nominal time plus the expected
cost of a failed print), so risky jobs get extra room before tight deadlines.
"""
from __future__ import annotations

import math

from ortools.sat.python import cp_model

from .models import Job, Printer, Slot
from .risk import expected_minutes

W_MISS = 100_000   # per missed deadline
W_LATE = 10        # per minute of lateness
W_TURN = 1         # per minute of turnaround


def schedule(jobs: list[Job], printers: list[Printer], busy=None, now: int = 0,
             time_limit: float = 10.0, workers: int = 4) -> list[Slot]:
    """Plan `jobs` on `printers`.

    busy: {printer_name: [(start_min, end_min), ...]} windows that are unavailable
          (jobs already running, or a printer that is down).
    now:  nothing may start before this minute.
    """
    if not jobs:
        return []
    if len({j.name for j in jobs}) != len(jobs):
        raise ValueError("Job names must be unique")
    busy = busy or {}
    dur = {j.name: expected_minutes(j) for j in jobs}
    last_busy = max((e for ws in busy.values() for _, e in ws), default=0)
    horizon = (max(now, max(math.ceil(j.release * 60) for j in jobs))
               + sum(dur.values()) + last_busy)

    m = cp_model.CpModel()
    lanes: dict[str, list] = {p.name: [] for p in printers}
    for p in printers:
        for s, e in busy.get(p.name, []):
            if e > s:
                lanes[p.name].append(m.NewFixedSizeIntervalVar(s, e - s, f"busy_{p.name}_{s}"))

    start, end, chosen, cost = {}, {}, {}, []
    for j in jobs:
        d = dur[j.name]
        lo = max(now, math.ceil(j.release * 60))
        s = m.NewIntVar(lo, horizon, f"s_{j.name}")
        e = m.NewIntVar(lo + d, horizon + d, f"e_{j.name}")
        m.Add(e == s + d)
        start[j.name], end[j.name] = s, e

        options = []
        for p in printers:
            if j.material in p.materials:
                lit = m.NewBoolVar(f"{j.name}_on_{p.name}")
                lanes[p.name].append(m.NewOptionalIntervalVar(s, d, e, lit, f"i_{j.name}_{p.name}"))
                chosen[(j.name, p.name)] = lit
                options.append(lit)
        if not options:
            raise ValueError(f"No printer supports {j.material} for job {j.name!r}")
        m.AddExactlyOne(options)

        late = m.NewIntVar(0, horizon + d, f"late_{j.name}")
        is_late = m.NewBoolVar(f"is_late_{j.name}")
        m.Add(late >= e - round(j.deadline * 60))
        m.Add(late == 0).OnlyEnforceIf(is_late.Not())
        cost += [W_MISS * is_late, W_LATE * late, W_TURN * (e - round(j.release * 60))]

    for intervals in lanes.values():
        m.AddNoOverlap(intervals)
    m.Minimize(sum(cost))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = 0
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"Scheduler found no plan ({solver.StatusName(status)})")

    slots = []
    for j in jobs:
        printer = next(p.name for p in printers if (j.name, p.name) in chosen
                       and solver.Value(chosen[(j.name, p.name)]))
        s = solver.Value(start[j.name])
        slots.append(Slot(j, printer, s, s + dur[j.name]))
    return sorted(slots, key=lambda x: x.start)
