"""Simple rule-based failure-risk estimate.

This is a hand-written rule, NOT a trained model: longer prints and trickier
materials fail more often. The numbers are assumptions chosen for the
simulation, not measurements. Replace with real print logs when available.
"""
from __future__ import annotations

import random

from .models import Job

MATERIAL_FACTOR = {"PLA": 1.0, "PETG": 1.25, "TPU": 1.6}
MAX_FAILED_ATTEMPTS = 3


def failure_risk(job: Job) -> float:
    """Probability that one attempt at this job fails (0..0.6)."""
    base = 0.02 + 0.012 * job.hours
    return min(0.6, base * MATERIAL_FACTOR.get(job.material, 1.2))


def nominal_minutes(job: Job) -> int:
    return round(job.hours * 60)


def expected_minutes(job: Job) -> int:
    """Planning duration: nominal time plus the expected cost of a reprint."""
    return round(job.hours * 60 * (1 + failure_risk(job)))


def actual_minutes(job: Job, rng: random.Random) -> float:
    """Simulate one real run: failed attempts waste part of the print, then it is redone."""
    nominal = job.hours * 60
    wasted = 0.0
    for _ in range(MAX_FAILED_ATTEMPTS):
        if rng.random() < failure_risk(job):
            wasted += rng.random() * nominal
        else:
            break
    return wasted + nominal
