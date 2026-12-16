"""Run first-come-first-served and MakerQueue on the same demo queue and compare.

    python compare.py              # tables for a normal day and a day with an outage
    python compare.py --trials 1000 --plot docs/comparison.png
"""
import argparse
import random
from pathlib import Path

from makerqueue import (apply_outage, draw_durations, edf, execute, fcfs, metrics,
                        nominal_durations, schedule)
from makerqueue.sample_data import JOBS, OUTAGE, PRINTERS

STRATEGIES = {"First come, first served": fcfs, "Earliest deadline first": edf,
              "MakerQueue (CP-SAT)": schedule}


def plan(planner, outage):
    slots = planner(JOBS, PRINTERS)
    return apply_outage(slots, outage, JOBS, PRINTERS, planner) if outage else slots


def scenario(title, outage, trials, seed):
    print(f"\n=== {title} ===")
    plans = {name: plan(p, outage) for name, p in STRATEGIES.items()}
    rng = random.Random(seed)
    days = [draw_durations(JOBS, rng) for _ in range(trials)]   # same random days for both

    head = f"{'':26}{'missed':>8}{'late (h)':>10}{'avg wait (h)':>14}{'finish (h)':>12}"
    print("No print failures (everything prints first time):")
    print(head)
    runs = {}
    for name, slots in plans.items():
        runs[name] = execute(slots, nominal_durations(JOBS), outage)
        m = metrics(runs[name])
        print(f"{name:26}{m['missed']:>5.0f}/{len(JOBS)}{m['late_h']:>10.1f}{m['wait_h']:>14.1f}{m['makespan_h']:>12.1f}")

    print(f"\nWith random print failures (average over {trials} simulated days):")
    print(head)
    for name, slots in plans.items():
        ms = [metrics(execute(slots, d, outage)) for d in days]
        avg = {k: sum(m[k] for m in ms) / trials for k in ms[0]}
        print(f"{name:26}{avg['missed']:>5.1f}/{len(JOBS)}{avg['late_h']:>10.1f}{avg['wait_h']:>14.1f}{avg['makespan_h']:>12.1f}")
    return runs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trials", type=int, default=500)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--plot", help="save a Gantt chart of the outage day to this PNG path")
    args = ap.parse_args()

    print(f"{len(JOBS)} jobs, {len(PRINTERS)} printers (demo data, simulated failures)")
    scenario("Normal day", None, args.trials, args.seed)
    runs = scenario(f"{OUTAGE.printer} fails at hour {OUTAGE.at:g}, down {OUTAGE.duration:g} h",
                    OUTAGE, args.trials, args.seed)
    if args.plot:
        from makerqueue.plot import gantt
        Path(args.plot).parent.mkdir(parents=True, exist_ok=True)
        panels = [(f"{name}: {metrics(r)['missed']:.0f} of {len(JOBS)} deadlines missed", r)
                  for name, r in runs.items()]
        gantt(panels, PRINTERS, JOBS, OUTAGE, args.plot)
        print(f"\nChart saved to {args.plot}")


if __name__ == "__main__":
    main()

