"""Made-up demo data: a morning queue at a small makerspace (not real EXLAB data).

Time zero is shop opening. Deadlines are hours after opening. Jobs are listed
in the order they were submitted, so that is the order a plain queue serves them.
"""
from .models import Job, Outage, Printer

PRINTERS = [
    Printer("Printer A", frozenset({"PLA", "PETG"})),
    Printer("Printer B", frozenset({"PLA", "PETG", "TPU"})),   # only one that can print TPU
    Printer("Printer C", frozenset({"PLA"})),
]

JOBS = [
    Job("Robotics gearbox housing", "robotics club", 9.0, 40, "PETG"),
    Job("Capstone enclosure", "senior design", 11.0, 60, "PLA"),
    Job("Art sculpture", "art student", 8.0, 72, "PLA"),
    Job("Prototype bracket", "engineering", 2.0, 6, "PLA"),
    Job("Phone stand", "student", 1.5, 30, "PLA"),
    Job("Cosplay helmet piece", "cosplay group", 10.0, 70, "PLA"),
    Job("Flexible gasket", "engineering", 3.0, 12, "TPU"),
    Job("Demo day nameplate", "student", 1.0, 5, "PLA"),
    Job("Architecture model", "architecture", 7.0, 28, "PLA"),
    Job("Drone arm", "drone club", 4.0, 14, "PETG"),
    Job("Cable clips x20", "student", 2.5, 20, "PLA"),
    Job("Chess set", "student", 6.0, 48, "PLA"),
    Job("Sensor mount", "engineering", 2.0, 9, "PETG"),
    Job("Lamp shade", "student", 5.0, 36, "PLA"),
]

# Demo outage: Printer B (the only TPU printer) fails 5 hours in and is down 4 hours.
OUTAGE = Outage("Printer B", at=5.0, duration=4.0)
