import random

import pytest

from makerqueue import (Job, Outage, Printer, apply_outage, draw_durations, edf, execute,
                        expected_minutes, failure_risk, fcfs, metrics, nominal_durations,
                        schedule)
from makerqueue.sample_data import JOBS, OUTAGE, PRINTERS

PLANNERS = [fcfs, edf, schedule]


def assert_valid(slots, jobs, printers):
    assert sorted(s.job.name for s in slots) == sorted(j.name for j in jobs)  # each job exactly once
    by_name = {p.name: p for p in printers}
    lanes = {}
    for s in slots:
        assert s.job.material in by_name[s.printer].materials       # printer can print it
        assert s.start >= s.job.release * 60                         # not before submission
        lanes.setdefault(s.printer, []).append(s)
    for lane in lanes.values():
        lane.sort(key=lambda s: s.start)
        for a, b in zip(lane, lane[1:]):
            assert a.end <= b.start                                   # no overlap on a printer


@pytest.mark.parametrize("planner", PLANNERS)
def test_plans_are_valid(planner):
    assert_valid(planner(JOBS, PRINTERS), JOBS, PRINTERS)


def test_makerqueue_beats_fcfs_on_deadlines():
    missed = {}
    for planner in (fcfs, schedule):
        runs = execute(planner(JOBS, PRINTERS), nominal_durations(JOBS))
        missed[planner.__name__] = metrics(runs)["missed"]
    assert missed["schedule"] < missed["fcfs"]


def test_fcfs_respects_queue_order():
    starts = [s.start for s in sorted(fcfs(JOBS, PRINTERS), key=lambda s: JOBS.index(s.job))]
    assert starts == sorted(starts)


def test_release_times_respected():
    jobs = [Job("late arrival", "x", 1, 20, "PLA", release=3.0), Job("early", "x", 2, 20, "PLA")]
    printers = [Printer("P", frozenset({"PLA"}))]
    for planner in PLANNERS:
        slots = {s.job.name: s for s in planner(jobs, printers)}
        assert slots["late arrival"].start >= 180


def test_no_printer_for_material_raises():
    jobs = [Job("tpu part", "x", 1, 10, "TPU")]
    printers = [Printer("P", frozenset({"PLA"}))]
    for planner in PLANNERS:
        with pytest.raises(ValueError):
            planner(jobs, printers)


def test_risk_grows_with_length_and_material():
    short, long_ = Job("a", "x", 1, 10), Job("b", "x", 10, 10)
    assert failure_risk(long_) > failure_risk(short)
    assert failure_risk(Job("c", "x", 5, 10, "TPU")) > failure_risk(Job("d", "x", 5, 10, "PLA"))
    assert expected_minutes(long_) > long_.hours * 60


@pytest.mark.parametrize("planner", [fcfs, schedule])
def test_outage_replan(planner):
    plan = planner(JOBS, PRINTERS)
    new = apply_outage(plan, OUTAGE, JOBS, PRINTERS, planner)
    assert_valid(new, JOBS, PRINTERS)
    # nothing is placed on the broken printer while it is down
    for s in new:
        if s.printer == OUTAGE.printer:
            assert s.end <= OUTAGE.start_min or s.start >= OUTAGE.end_min
    # jobs that finished before the outage are untouched
    done = {(s.job.name, s.printer, s.start) for s in plan if s.end <= OUTAGE.start_min}
    assert done <= {(s.job.name, s.printer, s.start) for s in new}


def test_failures_only_delay_jobs():
    plan = schedule(JOBS, PRINTERS)
    clean = {r.job.name: r.end for r in execute(plan, nominal_durations(JOBS))}
    messy = execute(plan, draw_durations(JOBS, random.Random(1)))
    assert all(r.end >= clean[r.job.name] - 1e-9 for r in messy)


def test_outage_window_properties():
    o = Outage("P", at=2.0, duration=1.5)
    assert (o.start_min, o.end_min) == (120, 210)
