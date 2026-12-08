"""
Pie-of-pie of revised-workflow outcomes (scenario A, current main reading).
Left: where the flowchart sends all 30 patients.
Right: Dr Gupta's final diagnosis among patients routed to the full work-up.

Reads outputs/tables/flowchart_v2_patient_paths.csv (run flowchart_v2.py first).
Usage:  masld_env/bin/python plot_flowchart_outcomes.py
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch

IN = "outputs/tables/flowchart_v2_patient_paths.csv"
OUT = "outputs/figures/flowchart_v2_outcomes_pie.png"

# Color follows the diagnosis in both pies; routing categories are neutral.
COLORS = {
    "MASLD": "#257de0",
    "MetALD": "#f47230",
    "MASLD/MetALD": "#f47230",   # reviewer's combined label: shares the MetALD hue
    "ALD": "#00b894",
    "Full work-up": "#8c8c8c",
    "Unresolved": "#d0d0d0",
}
TEXT, TEXT_2, SURFACE = "#191919", "#666666", "#ffffff"


def main():
    d = pd.read_csv(IN)
    outcome = (d["outcome_A"]
               .replace({"Complete rule-out workup": "Full work-up"})
               .where(lambda s: ~s.str.startswith("Unresolved"), "Unresolved"))
    n = len(d)

    outer_order = ["MASLD", "MetALD", "ALD", "Full work-up", "Unresolved"]
    outer = outcome.value_counts().reindex(outer_order, fill_value=0)
    shown = outer[outer > 0]
    wu = d.loc[outcome == "Full work-up", "reference"].value_counts()
    wu = wu.reindex([k for k in ["MASLD", "MASLD/MetALD", "ALD"] if k in wu.index])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5.6),
                                   gridspec_kw={"width_ratios": [1.35, 1]})
    fig.patch.set_facecolor(SURFACE)
    wedge = dict(edgecolor=SURFACE, linewidth=2)

    # Rotate so the full work-up wedge is centered on the right (facing pie 2).
    vals = shown.values
    i_wu = list(shown.index).index("Full work-up")
    mid = (vals[:i_wu].sum() + vals[i_wu] / 2) / vals.sum() * 360
    explode = [0.08 if k == "Full work-up" else 0 for k in shown.index]
    w1, _ = ax1.pie(vals, colors=[COLORS[k] for k in shown.index], startangle=-mid,
                    counterclock=True, explode=explode, wedgeprops=wedge, radius=1)
    for w, k, v in zip(w1, shown.index, vals):
        ang = (w.theta1 + w.theta2) / 2
        x, y = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        lab = f"{k}\n{v} ({v / n:.0%})"
        if k == "Full work-up":   # inside its own wedge (dark ink on mid-gray, ~6:1)
            ax1.text(x * 0.62 + w.center[0], y * 0.62 + w.center[1], lab, ha="center",
                     va="center", fontsize=10.5, color=TEXT, fontweight="bold")
            continue
        ax1.annotate(lab, xy=(x * 0.98, y * 0.98), xytext=(x * 1.32, y * 1.25),
                     ha="center", va="center", fontsize=10.5, color=TEXT,
                     arrowprops=dict(arrowstyle="-", color=TEXT_2, lw=0.8))
    ax1.set_title(f"Revised workflow outcome (n = {n})", fontsize=12.5,
                  color=TEXT, y=1.0)
    if outer["ALD"] == 0:
        ax1.text(0, -1.62, "No patient reached the ALD box (0)", ha="center",
                 fontsize=9.5, color=TEXT_2)

    # Pie 2: final diagnosis within full work-up
    m = wu.sum()
    w2, _ = ax2.pie(wu.values, colors=[COLORS[k] for k in wu.index], startangle=90,
                    counterclock=False, wedgeprops=wedge, radius=0.72)
    for w, k, v in zip(w2, wu.index, wu.values):
        ang = (w.theta1 + w.theta2) / 2
        x, y = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        ax2.annotate(f"{k}\n{v} ({v / m:.0%})", xy=(x * 0.71, y * 0.71),
                     xytext=(x * 1.08, y * 1.05), ha="center", va="center",
                     fontsize=10, color=TEXT,
                     arrowprops=dict(arrowstyle="-", color=TEXT_2, lw=0.8))
    ax2.set_title(f"Full work-up: final diagnosis (n = {m})",
                  fontsize=12.5, color=TEXT, y=1.0)
    ax2.set_xlim(-1.35, 1.35); ax2.set_ylim(-1.7, 1.55)

    # Connector lines from the full work-up wedge to pie 2
    w = w1[i_wu]
    cx, cy = w.center
    r = w.r
    for theta, y2 in [(w.theta2, 0.72), (w.theta1, -0.72)]:
        x1 = cx + r * np.cos(np.radians(theta)); y1 = cy + r * np.sin(np.radians(theta))
        con = ConnectionPatch(xyA=(0, y2), coordsA=ax2.transData,
                              xyB=(x1, y1), coordsB=ax1.transData,
                              color=TEXT_2, lw=0.9)
        fig.add_artist(con)

    for ax in (ax1, ax2):
        ax.set_aspect("equal")
    ax1.set_xlim(-1.65, 1.65); ax1.set_ylim(-1.7, 1.55)

    fig.text(0.5, 0.015,
             "Unresolved = Liver_004 (no HBV/HCV result). "
             "MASLD/MetALD = reviewer's combined label.",
             ha="center", fontsize=8.5, color=TEXT_2, wrap=True)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=200, facecolor=SURFACE)
    print("saved", OUT)


if __name__ == "__main__":
    main()
