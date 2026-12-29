#!/usr/bin/env python3
"""End-to-end job wall-time figure for docs (emphasis form: BloodGraph red,
competitors in de-emphasis gray; log time axis; every bar direct-labeled).
Measured values come from bench/job_bench.py runs (see bench/RESULTS.md).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BG = "#b3202e"      # brand red (emphasis)
CTX1 = "#55524c"    # de-emphasis dark gray (igraph)
CTX2 = "#a8a499"    # de-emphasis light gray (networkx)
INK = "#0b0b0b"
MUT = "#52514e"

jobs = ["Cold start", "Import 1M edges", "Analyze job (BA 100k)", "Pagerank @ 1M"]
tools = ["bloodgraph", "igraph", "networkx"]
colors = {"bloodgraph": BG, "igraph": CTX1, "networkx": CTX2}

# seconds; None = did not finish inside the 600 s limit
data = {
    "Cold start":            {"bloodgraph": 0.003, "igraph": 0.66, "networkx": 0.25},
    "Import 1M edges":       {"bloodgraph": 0.55,  "igraph": 1.00, "networkx": 3.41},
    "Analyze job (BA 100k)": {"bloodgraph": 0.54,  "igraph": 25.4, "networkx": 257.5},
    "Pagerank @ 1M":         {"bloodgraph": 0.52,  "igraph": 4.26, "networkx": 31.5},
}

fig, ax = plt.subplots(figsize=(8.2, 4.6), dpi=160)
h = 0.24
ys = np.arange(len(jobs))[::-1]

for i, tool in enumerate(tools):
    offs = (1 - i) * h
    vals = [data[j][tool] for j in jobs]
    for y, v in zip(ys, vals):
        if v is None:
            continue
        ax.barh(y + offs, v, height=h * 0.82, color=colors[tool],
                edgecolor="white", linewidth=0.5)

def fmt(v):
    if v >= 100: return f"{v:.0f} s"
    if v >= 10:  return f"{v:.1f} s"
    if v >= 1:   return f"{v:.2f} s"
    return f"{v*1000:.0f} ms"

# direct labels + DNF marks
for i, tool in enumerate(tools):
    offs = (1 - i) * h
    for y, j in zip(ys, jobs):
        v = data[j][tool]
        if v is None:
            ax.text(0.62, y + offs, "DNF (600 s limit)", va="center",
                    ha="left", fontsize=7.5, color=MUT, style="italic")
        else:
            ax.text(v * 1.15, y + offs, fmt(v), va="center", ha="left",
                    fontsize=7.5, color=INK)

ax.set_xscale("log")
ax.set_xlim(0.002, 900)
ax.set_ylim(-0.55, len(jobs) - 0.4)
ax.set_yticks(ys)
ax.set_yticklabels(jobs, fontsize=9, color=INK)
ax.set_xlabel("wall time (seconds, log scale)", fontsize=8.5, color=MUT)
ax.set_title("Whole job, cold process: build + analyze + output",
             fontsize=10.5, color=INK, loc="left", pad=10)
ax.tick_params(axis="x", labelsize=7.5, colors=MUT)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#d9d6cf")
ax.grid(axis="x", which="major", color="#e8e5df", linewidth=0.6)
ax.set_axisbelow(True)

# series identity: direct labels on the analyze-job group + legend
handles = [plt.Rectangle((0, 0), 1, 1, color=colors[t]) for t in tools]
ax.legend(handles, tools, fontsize=8, frameon=False, loc="lower right",
          ncol=3, bbox_to_anchor=(1.0, -0.02))

fig.tight_layout()
fig.savefig("docs/img/job_bench.png", bbox_inches="tight", facecolor="white")
print("wrote docs/img/job_bench.png")
