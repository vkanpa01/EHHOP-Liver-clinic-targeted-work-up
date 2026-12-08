"""
Three-layer Sankey:
  left   = revised workflow outcome
  middle = diagnosis after the full work-up (only for patients routed there)
  right  = final diagnosis on physician review
Patients the workflow diagnoses directly flow straight from left to right.
No separate work-up diagnosis is recorded, so the middle layer uses the
physician-review label (WORKUP_DX_COL); swap in another column if one exists.

Reads outputs/tables/flowchart_v2_patient_paths.csv (scenario A, current main
reading); run flowchart_v2.py first.   Usage: masld_env/bin/python plot_flowchart_sankey.py
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path

IN = "outputs/tables/flowchart_v2_patient_paths.csv"
OUT = "outputs/figures/flowchart_v2_sankey.png"
WORKUP_DX_COL = "reference"

COLORS = {
    "MASLD": "#257de0", "MetALD": "#f47230", "MASLD/MetALD": "#f47230",
    "ALD": "#00b894", "Full work-up": "#8c8c8c", "Unresolved": "#c8c8c8",
}
TEXT, TEXT_2, SURFACE = "#191919", "#666666", "#ffffff"
LEFT = ["MASLD", "MetALD", "ALD", "Full work-up", "Unresolved"]
DX = ["MASLD", "MASLD/MetALD", "ALD"]
LABEL = {"MASLD/MetALD": "MASLD/MetALD*"}
X = {"L": 0.0, "M": 0.5, "R": 1.0}
W, GAP, MGAP = 0.03, 1.6, 1.0     # node width; gaps in patient units


def band(ax, x0, y0, x1, y1, v, color, lw=0.8):
    """Bezier band of thickness v from top y0 at x0 to top y1 at x1."""
    xm = (x0 + x1) / 2
    verts = [(x0, y0), (xm, y0), (xm, y1), (x1, y1),
             (x1, y1 - v), (xm, y1 - v), (xm, y0 - v), (x0, y0 - v), (x0, y0)]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
             Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor=color, alpha=0.45,
                           edgecolor=SURFACE, lw=lw, zorder=1))


def stack(counts, order, top, gap):
    pos, y = {}, top
    for k in order:
        v = counts.get(k, 0)
        if v:
            pos[k] = (y - v, y)
            y -= v + gap
    return pos


def node(ax, x, b, t, color, text, side):
    ax.add_patch(Rectangle((x, b), W, t - b, color=color, lw=0, zorder=3))
    if side == "left":
        ax.text(x - 0.015, (b + t) / 2, text, ha="right", va="center",
                fontsize=10.5, color=TEXT, zorder=4)
    else:
        ax.text(x + W + 0.015, (b + t) / 2, text, ha="left", va="center",
                fontsize=10.5 if side == "right" else 9.5, color=TEXT, zorder=4,
                bbox=None if side == "right" else
                dict(boxstyle="round,pad=0.2", fc=SURFACE, ec="none", alpha=0.9))


def count(ax, x, y, v):
    ax.text(x, y, str(v), ha="center", va="center", fontsize=9, color=TEXT, zorder=4,
            bbox=dict(boxstyle="round,pad=0.15", fc=SURFACE, ec="none", alpha=0.85))


def main():
    d = pd.read_csv(IN)
    n = len(d)
    d["wf"] = (d["outcome_A"].replace({"Complete rule-out workup": "Full work-up"})
               .where(lambda s: ~s.str.startswith("Unresolved"), "Unresolved"))
    d["final"] = d["reference"]
    wu = d["wf"] == "Full work-up"
    d["mid"] = None
    d.loc[wu, "mid"] = d.loc[wu, WORKUP_DX_COL]

    lc = d["wf"].value_counts().to_dict()
    rc = d["final"].value_counts().to_dict()
    mc = d.loc[wu, "mid"].value_counts().to_dict()

    h = n + GAP * (sum(v > 0 for v in lc.values()) - 1)
    L = stack(lc, LEFT, h, GAP)
    R = stack(rc, DX, h, GAP)
    shift = (min(b for b, _ in L.values()) - min(b for b, _ in R.values())) / 2
    R = {k: (b + shift, t + shift) for k, (b, t) in R.items()}
    wb, wt = L["Full work-up"]
    mh = sum(mc.values()) + MGAP * (len(mc) - 1)
    M = stack(mc, DX, (wb + wt) / 2 + mh / 2, MGAP)

    fig, ax = plt.subplots(figsize=(11, 6.6))
    fig.patch.set_facecolor(SURFACE)
    lcur = {k: t for k, (_, t) in L.items()}
    mcur_in = {k: t for k, (_, t) in M.items()}
    mcur_out = dict(mcur_in)
    rcur = {k: t for k, (_, t) in R.items()}

    # right-side arrival order: direct sources in LEFT order, work-up split in its place
    sources = []
    for lk in LEFT:
        if lk == "Full work-up":
            sources += [("M", k) for k in DX if k in M]
        elif lk in L:
            sources.append(("L", lk))

    # left -> middle (work-up only) and left -> right (direct)
    for lk in [k for k in LEFT if k in L]:
        for dk in DX:
            if lk == "Full work-up":
                v = int((wu & (d["mid"] == dk)).sum())
                if v:
                    band(ax, X["L"] + W, lcur[lk], X["M"], mcur_in[dk], v, COLORS[dk])
                    count(ax, X["L"] + W + 0.035, lcur[lk] - v / 2, v)
                    lcur[lk] -= v
                    mcur_in[dk] -= v
    for kind, sk in sources:
        for dk in DX:
            if kind == "L":
                v = int(((d["wf"] == sk) & (d["final"] == dk)).sum())
            else:
                v = int((wu & (d["mid"] == sk) & (d["final"] == dk)).sum())
            if not v:
                continue
            if kind == "L":
                # level to the middle column (clear of the work-up nodes), then curve
                band(ax, X["L"] + W, lcur[sk], X["M"] + W / 2, lcur[sk], v, COLORS[dk], lw=0)
                band(ax, X["M"] + W / 2, lcur[sk], X["R"], rcur[dk], v, COLORS[dk], lw=0)
                count(ax, X["L"] + W + 0.035, lcur[sk] - v / 2, v)
                lcur[sk] -= v
            else:
                band(ax, X["M"] + W, mcur_out[sk], X["R"], rcur[dk], v, COLORS[dk])
                mcur_out[sk] -= v
            rcur[dk] -= v

    for k, (b, t) in L.items():
        node(ax, X["L"], b, t, COLORS[k], f"{k}\n{lc[k]} ({lc[k] / n:.0%})", "left")
    for k, (b, t) in M.items():
        node(ax, X["M"], b, t, COLORS[k], f"{LABEL.get(k, k)} {mc[k]}", "mid")
    for k, (b, t) in R.items():
        node(ax, X["R"], b, t, COLORS[k],
             f"{LABEL.get(k, k)}\n{rc[k]} ({rc[k] / n:.0%})", "right")

    top = h + 1.3
    for x, title in [(X["L"], "Revised workflow\noutcome"),
                     (X["M"], "Diagnosis after\nfull work-up†"),
                     (X["R"], "Final diagnosis\n(physician review)")]:
        ax.text(x + W / 2, top, title, ha="center", va="bottom", fontsize=11,
                color=TEXT, fontweight="bold")
    notes = ["*Reviewer's combined label.",
             "†No separate work-up label is recorded; shown is the physician-review diagnosis.",
             f"Unresolved = no HBV/HCV result. No patient reached the workflow's ALD endpoint. "
             f"n = {n}; numbers are patients."]
    for i, t in enumerate(notes):
        ax.text(0.5, -1.6 - i * 1.05, t, ha="center", fontsize=8.5, color=TEXT_2)
    ax.set_xlim(-0.28, 1.3)
    ax.set_ylim(-4.6, top + 3.2)
    ax.axis("off")
    fig.tight_layout()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=200, facecolor=SURFACE)
    print("saved", OUT)


if __name__ == "__main__":
    main()
