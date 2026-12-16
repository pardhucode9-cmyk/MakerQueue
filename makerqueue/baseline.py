"""First come, first served baseline: what a plain shared queue does."""
from __future__ import annotations

from .models import Job, Printer, Slot
from .risk import nominal_minutes


def earliest_start(busy: list[tuple[int, int]], ready: int, duration: int) -> int:
    """Earliest time >= ready where `duration` minutes fit between busy windows."""
    t = ready
    for s, e in sorted(busy):
        if t + duration <= s:
            break
        if t < e:
            t = e
    return t


def fcfs(jobs: list[Job], printers: list[Printer], busy=None, now: int = 0, priority=None) -> list[Slot]:
    """Take jobs in submission order; give each the printer that can start it soonest.

    A job never starts before an earlier-queued job (strict queue order).
    Plans with nominal print time: a plain queue has no failure prediction.
    `priority(job)` replaces submit time as the queue order (used by edf).
    """
    windows = {p.name: list((busy or {}).get(p.name, [])) for p in printers}
    key = priority or (lambda j: j.release)
    order = sorted(range(len(jobs)), key=lambda i: (key(jobs[i]), i))
    slots: list[Slot] = []
    last_start = now
    for i in order:
        job = jobs[i]
        dur = nominal_minutes(job)
        ready = max(now, round(job.release * 60), last_start)
        best = None
        for p in printers:
            if job.material not in p.materials:
                continue
            start = earliest_start(windows[p.name], ready, dur)
            if best is None or start < best[0]:
                best = (start, p.name)
        if best is None:
            raise ValueError(f"No printer supports {job.material} for job {job.name!r}")
        start, pname = best
        windows[pname].append((start, start + dur))
        slots.append(Slot(job, pname, start, start + dur))
        last_start = start
    return sorted(slots, key=lambda s: s.start)


def edf(jobs: list[Job], printers: list[Printer], busy=None, now: int = 0) -> list[Slot]:
    """Earliest deadline first: the same greedy queue, sorted by deadline.

    A stronger baseline than FCFS. It shows how much of MakerQueue's gain comes
    from plain sorting and how much from optimising the whole plan.
    """
    return fcfs(jobs, printers, busy, now, priority=lambda j: j.deadline)
