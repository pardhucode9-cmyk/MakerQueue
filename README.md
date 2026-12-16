# MakerQueue

A deadline-aware scheduler for shared 3D printers.

In a makerspace a few printers serve many people, and prints take hours. If jobs
run in submission order, someone with a deadline can wait behind someone
without one, and a failed print pushes everything behind it later. MakerQueue
decides which job goes on which printer and when, using the deadlines, the
materials each printer supports, and an estimate of how likely each print is to
fail. It rebuilds the plan when a printer goes down.

It grew out of my earlier scheduling project, AeroTwin (aircraft maintenance
planning with the same OR-Tools solver). Shared 3D printers are a smaller,
more familiar version of the same problem.

## What is built

| Piece | File | Status |
|---|---|---|
| Scheduler: assigns and orders jobs on printers (OR-Tools CP-SAT) | `makerqueue/scheduler.py` | working |
| Baselines: first come first served, earliest deadline first | `makerqueue/baseline.py` | working |
| Material constraints (e.g. only one printer can print TPU) | `makerqueue/scheduler.py` | working |
| Failure-risk estimate (a simple rule, **not** a trained model) | `makerqueue/risk.py` | working |
| Replanning when a printer goes down | `makerqueue/replan.py` | working |
| Simulation of failed prints and scoring | `makerqueue/simulate.py` | working |
| Comparison script and Gantt chart | `compare.py`, `makerqueue/plot.py` | working |
| Interactive web demo: edit the queue, break a printer, compare strategies, hover the charts | `webapp/` | working (runs locally) |
| Tests | `tests/` | 15 passing |

## Planned, not built

- Camera-based detection of failing prints (needs a camera and real footage)
- A failure model trained on real print logs instead of the hand-written rule
- A student-facing dashboard with real users: submitting jobs and seeing a live queue position (the demo above is a single-user sandbox with no accounts or saved data)
- Re-solving automatically each time a new job is submitted
- Public hosting (the demo currently runs on your own machine)

## How the scheduler works

Every job is placed on one printer that supports its material, and printers
can only run one job at a time. The solver minimises, in this priority order:

1. the number of missed deadlines
2. total lateness
3. average turnaround (finish time minus submit time)

Each job is planned with its *expected* duration: nominal print time plus the
expected cost of a reprint, using the failure-risk rule. Longer prints and
trickier materials (PETG, TPU) get more room. When a printer goes down, jobs
that already finished or are running elsewhere stay put, the job on the broken
printer is lost and restarts, and everything not yet started is re-planned
around the repair window.

## Run it

```
pip install -r requirements.txt
python compare.py --plot docs/comparison.png     # tables and chart in the terminal
python -m uvicorn webapp.app:app                 # interactive demo at http://127.0.0.1:8000
python -m pytest
```

The web demo lets you edit the queue, add or remove jobs, break a printer, and
see all three strategies side by side with hoverable schedules.

## Results on the demo queue

14 made-up jobs, 3 printers (A: PLA/PETG, B: PLA/PETG/TPU, C: PLA), all jobs
waiting when the shop opens. Numbers below are averages over 500 simulated days
in which prints can fail and be redone, with the same random days used for
every strategy.

**Normal day**

| Strategy | Deadlines missed | Total late (h) | Avg wait (h) |
|---|---|---|---|
| First come, first served | 6.0 / 14 | 37.4 | 11.7 |
| Earliest deadline first | 0.0 / 14 | 0.0 | 7.5 |
| MakerQueue | 0.0 / 14 | 0.0 | 5.9 |

**Printer B (the only TPU printer) fails at hour 5 for 4 hours**

| Strategy | Deadlines missed | Total late (h) | Avg wait (h) |
|---|---|---|---|
| First come, first served | 6.5 / 14 | 76.5 | 16.4 |
| Earliest deadline first | 0.1 / 14 | 0.2 | 7.6 |
| MakerQueue | 0.1 / 14 | 0.2 | 7.1 |

![Schedules on the outage day](docs/comparison.png)

### What these results do and do not show

- Against first come, first served the gain is large: the queue holds short,
  urgent jobs behind long ones with distant deadlines, and a plain queue misses
  about 6 of 14 deadlines.
- **Simply sorting by deadline (EDF) captures almost all of that gain.** On
  this queue MakerQueue's extra benefit over EDF is a lower average wait on a
  normal day (5.9 h vs 7.5 h). On the outage day the two are about equal, and
  EDF finishes the whole queue earlier.
- The demo queue is made up and was written to include urgent jobs stuck behind
  long ones. It shows the method works, not how much EXLAB or any real
  makerspace would gain. A real queue could look very different.
- Failures are simulated from the hand-written risk rule, and the same rule is
  used to plan, so the planner has an advantage a real one would not.
- The scheduler plans the whole queue it can see at once. It does not yet
  re-solve as new jobs arrive.

## Assumptions

- Printers run around the clock once a job starts. All times are hours since shop opening.
- A failed print wastes a random fraction of its time and is restarted from scratch, up to 3 times.
- Failure risk is `(2% + 1.2% per hour) x material factor` (PLA 1.0, PETG 1.25, TPU 1.6), capped at 60%. These numbers are assumptions, not measurements.
- No setup or material-change time between jobs.

## Credits

Built by Pardhu Doppalapudi with assistance from Claude (Anthropic), an AI
coding assistant.
