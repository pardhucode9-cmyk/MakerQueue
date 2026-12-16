"""Core data types. All times inside the solver are integer minutes."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    name: str
    owner: str
    hours: float          # nominal print time
    deadline: float       # hours since shop opening (t = 0)
    material: str = "PLA"
    release: float = 0.0  # hours since opening when the job was submitted


@dataclass(frozen=True)
class Printer:
    name: str
    materials: frozenset


@dataclass(frozen=True)
class Slot:
    """A planned placement of a job on a printer (minutes)."""
    job: Job
    printer: str
    start: int
    end: int


@dataclass(frozen=True)
class Run:
    """What actually happened when a plan was executed (minutes)."""
    job: Job
    printer: str
    start: float
    end: float

    @property
    def late_minutes(self) -> float:
        return max(0.0, self.end - self.job.deadline * 60)


@dataclass(frozen=True)
class Outage:
    """A printer goes down at `at` hours and stays down for `duration` hours."""
    printer: str
    at: float
    duration: float

    @property
    def start_min(self) -> int:
        return round(self.at * 60)

    @property
    def end_min(self) -> int:
        return round((self.at + self.duration) * 60)
