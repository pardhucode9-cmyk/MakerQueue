"""Gantt chart comparing the two plans."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ON_TIME, LATE, DOWN = "#2a7ab0", "#e4572e", "#9a9a9a"


def gantt(panels, printers, jobs, outage, path):
    """panels: [(title, runs), ...] drawn top to bottom. Bar labels are job numbers (#1 = first in the list)."""
    number = {j.name: i + 1 for i, j in enumerate(jobs)}
    names = [p.name for p in printers]
    fig, axes = plt.subplots(len(panels), 1, figsize=(12, 3.4 * len(panels)), sharex=True)
    if len(panels) == 1:
        axes = [axes]
    for ax, (title, runs) in zip(axes, panels):
        for r in runs:
            y = names.index(r.printer)
            color = LATE if r.late_minutes > 1e-9 else ON_TIME
            ax.barh(y, (r.end - r.start) / 60, left=r.start / 60, color=color,
                    edgecolor="white", height=0.6)
            ax.text((r.start + r.end) / 120, y, f"#{number[r.job.name]}", ha="center",
                    va="center", color="white", fontsize=8, fontweight="bold")
        if outage:
            ax.barh(names.index(outage.printer), outage.duration, left=outage.at, color=DOWN,
                    alpha=0.6, hatch="//", edgecolor="white", height=0.6)
        ax.set_yticks(range(len(names)), names)
        ax.invert_yaxis()
        ax.set_title(title, loc="left", fontsize=11)
        ax.grid(axis="x", alpha=0.25)
    axes[-1].set_xlabel("Hours since shop opening")
    fig.legend(handles=[Patch(color=ON_TIME, label="meets deadline"),
                        Patch(color=LATE, label="misses deadline"),
                        Patch(facecolor=DOWN, hatch="//", label="printer down (work in progress is lost, not drawn)")],
               loc="lower center", fontsize=9, ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=140)
    plt.close(fig)
