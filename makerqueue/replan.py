"""Replanning when a printer goes down mid-day."""
from __future__ import annotations

from .models import Job, Outage, Printer, Slot


def apply_outage(slots: list[Slot], outage: Outage, jobs: list[Job],
                 printers: list[Printer], planner) -> list[Slot]:
    """Rebuild the plan from the moment `outage` starts.

    - Finished jobs stay as they were.
    - Jobs running on other printers keep running.
    - The job running on the broken printer is lost and must restart.
    - Everything not started yet is re-planned by `planner`, with the broken
      printer unavailable until it is repaired.

    planner(jobs, printers, busy, now) -> list[Slot]  (scheduler.schedule or baseline.fcfs)
    """
    t = outage.start_min
    kept: list[Slot] = []
    redo: set[str] = set()
    for s in slots:
        if s.end <= t:
            kept.append(s)
        elif s.start < t and s.printer != outage.printer:
            kept.append(s)                      # still printing elsewhere
        else:
            redo.add(s.job.name)                # interrupted or not started yet

    busy = {p.name: [] for p in printers}
    for s in kept:
        busy[s.printer].append((s.start, s.end))
    busy[outage.printer].append((t, outage.end_min))

    pool = [j for j in jobs if j.name in redo]  # keeps original submission order
    return sorted(kept + planner(pool, printers, busy, t), key=lambda s: s.start)
