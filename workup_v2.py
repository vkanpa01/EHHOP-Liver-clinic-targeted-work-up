"""
Full work-up workflow, applied to patients the revised flowchart routes to the
full work-up (flowchart_v2 scenario A).

Panels (from the work-up diagram):
  ALD         PEth
  HCV         HCV antibody with reflex RNA
  HBV         HBsAg (anti-HBs / anti-HBc not abstracted)
  Autoimmune  ANA, IgG, ASMA
  PBC         AMA (+ alkaline phosphatase, shown for context)
  Other       iron panel (Tsat, ferritin), ceruloplasmin, A1AT
  MASLD       everything else ruled out
Then Fibroscan → cirrhosis yes/no (kPa >= CIRRHOSIS_KPA; chart Y/N if no Fibroscan).

A panel is positive if any of its tests is recorded as 1 (abnormal). A panel with
an untested component and no positive result is "not ruled out".

Usage:  masld_env/bin/python workup_v2.py
"""

import numpy as np
import pandas as pd
import flowchart_v2 as fc

OUT = "outputs/tables/workup_v2_results.csv"
CIRRHOSIS_KPA = 15.0          # Baveno VII rule-in for compensated advanced chronic liver disease
ALCOHOL_FROM_AUD = False      # True: AUD = 1 also counts toward the ALD panel (not in the diagram)

PANELS = {
    "HCV": ["HCV antibody/RNA"],
    "HBV": ["HbsAg"],
    "Autoimmune": ["ANA", "IgG Quant", "ASMA"],
    "PBC": ["AMA"],
    "Iron": ["Tsat (normal 15-50)", "Ferritin (5-204)"],
    "Wilson": ["Ceruloplasmin (19-39)"],
    "A1AT": ["A1At (101-187)"],
}


def panel_status(row, cols):
    vals = [row[c] for c in cols]
    if any(v == 1 for v in vals):
        return "positive"
    if any(pd.isna(v) for v in vals):
        return "not ruled out"
    return "negative"


def main():
    d = fc.apply_flowchart(fc.load_data())
    xr = pd.read_excel(fc.DATA_PATH, sheet_name=fc.SHEET)
    xr = xr[xr["Dr Gupta Review"].notna()].reset_index(drop=True)
    raw = xr[[c for cols in PANELS.values() for c in cols]
             + ["Fib (kpa)", "Cirrhosis (Y/N)"]].apply(
        lambda s: s.map(fc._num) if s.name != "Cirrhosis (Y/N)" else s)
    d = pd.concat([d, raw], axis=1)
    w = d[d["fc_outcome"] == "Complete rule-out workup"].copy()

    rows = []
    for _, r in w.iterrows():
        status = {p: panel_status(r, cols) for p, cols in PANELS.items()}
        peth = r["peth_resolved"]
        ald = (peth is True) or (ALCOHOL_FROM_AUD and r["aud"] == 1)
        status["ALD (PEth)"] = ("positive" if ald else
                                "not ruled out" if pd.isna(peth) else "negative")
        positives = [p for p, s in status.items() if s == "positive"]
        not_ruled = [p for p, s in status.items() if s == "not ruled out"]
        non_sld = [p for p in positives if p != "ALD (PEth)"]

        if non_sld:
            outcome = "Positive non-SLD screen: " + ", ".join(non_sld)
        elif "ALD (PEth)" in positives:
            outcome = "ALD"
        elif not_ruled:
            outcome = "MASLD (incomplete rule-out)"
        else:
            outcome = "MASLD"

        kpa = r["Fib (kpa)"]
        if pd.notna(kpa):
            cirr = "Yes" if kpa >= CIRRHOSIS_KPA else "No"
            cirr_src = f"{kpa:g} kPa"
        else:
            cirr = "Yes" if str(r["Cirrhosis (Y/N)"]).strip().upper().startswith("Y") else "No"
            cirr_src = "no Fibroscan; chart"
        rows.append({
            "patient": r["patient"], "reviewer_dx": r["reference"],
            "workup_outcome": outcome,
            "positive_panels": ", ".join(positives) or "none",
            "not_ruled_out": ", ".join(not_ruled) or "none",
            "alp": r["alp"], "aud": r["aud"],
            "cirrhosis": cirr, "cirrhosis_basis": cirr_src,
            "cirrhosis_follow_up": ("AFP + US q6mo, EGD q1-2y, Child-Pugh, MELD"
                                    if cirr == "Yes" else
                                    "Yearly Fibroscan + FIB-4, cirrhosis prevention"),
        })
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    pd.set_option("display.width", 250, "display.max_colwidth", 60)
    print(out.drop(columns=["cirrhosis_follow_up"]).to_string(index=False))
    print()
    print(pd.crosstab(out["workup_outcome"], out["reviewer_dx"], margins=True))


if __name__ == "__main__":
    main()
