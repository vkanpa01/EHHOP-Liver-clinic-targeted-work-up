"""
Updated diagnostic workflow for suspected liver disease (Dec 2026 flowchart).
Runs directly on EHHOP_CHARTS_liver_update.xlsx, sheet "Cleaned limited variables".

    1. Any LFT > 5x ULN (ALT/AST ULN 25 F / 33 M)?   YES → Complete rule-out workup
    2. Suspicion of cholestatic liver disease?       YES → Complete rule-out workup
       (ALP elevated by LabCorp age/sex reference range)
    3. HBV/HCV testing shows infection?              YES → Viral hepatitis management
    4. Family hx of non-steatotic liver disease?     YES → Complete rule-out workup
    5. Non-steatotic abnormal ultrasound findings?   YES → Complete rule-out workup
    6. Elastography shows steatosis?                 NO  → Complete rule-out workup
    7. >= 1 cardiometabolic risk factor?
         YES → Alcohol 20-50/30-60 g/day or clinical suspicion?  YES → MetALD   NO → MASLD
         NO  → Alcohol >50/60 g/day?                             YES → ALD      NO → Complete rule-out workup

Each node returns True / False / NaN (not documented). NaN stops the patient
with outcome "Unresolved: <node>" unless a parameter says how to treat it.

Data gaps in the sheet (handled by parameters, see FLOW_PARAMS):
  - No alcohol quantity (g/day) → proxy from PEth result and AUD flag.
  - No family-history column    → FAMILY_HX_MISSING_AS (default False).
  - Ultrasound: CSV column "Non-steatotic ulstrasound findings" (1/0); blank =
    no non-steatotic finding documented → ULTRASOUND_MISSING_AS (default False).

Usage:  masld_env/bin/python flowchart_v2.py
"""

import re
import numpy as np
import pandas as pd

DATA_PATH = "EHHOP_CHARTS_liver_update.xlsx"
CSV_PATH = "EHHOP_CHARTS_liver(Limited variables).csv"  # study IDs, US findings
ALP_PATH = "alk_phos.xlsx"  # LabCorp age/sex-adjusted ALP flag (no IDs; matched on ALP value)
SHEET = "Cleaned limited variables"
OUT_DIR = "outputs/tables"

FLOW_PARAMS = dict(
    # Node 1 — LFT elevation
    ULN_F=25, ULN_M=33,                # U/L, ALT and AST, sex-specific (ACG)
    ULN_SEX_SPECIFIC=True,             # False: use ULN_UNISEX for ALT/AST
    ULN_UNISEX=40,
    ALP_ULN=126,                       # U/L (sheet reference range 38-126)
    LFT_MULT=5,                        # any LFT > 5x ULN → rule-out
    REQUIRE_ELEVATION=False,           # True: normal LFTs also → rule-out (literal box text)
    # Node 2 — cholestatic pattern
    CHOLESTATIC_RULE="labcorp_flag",   # "labcorp_flag": ALP elevated per LabCorp age/sex range
                                       # "r_factor": ALP > ULN and R < 2
                                       # "alp_2x":   ALP > 2x ULN and ALT < 2x ULN
    LFT_NODE_INCLUDES_ALP=True,        # node 1 >5x check: ALT/AST only, or also ALP
    R_CUTOFF=2.0,
    # Node 4/5 — not collected
    FAMILY_HX_MISSING_AS=False,
    USE_US_COLUMN=True,                # False: ignore CSV column, treat all as No
    ULTRASOUND_MISSING_AS=False,
    # Node 6 — elastography
    CAP_STEATOSIS_THRESHOLD=275,       # dB/m
    USE_STEATOSIS_GRADE=True,          # charted S1-S3 counts as steatosis
    # Node 7 — cardiometabolic (2023 Delphi criteria)
    BMI_CUT=25, A1C_CUT=5.7, SBP_CUT=130, DBP_CUT=85, TG_CUT=150,
    HDL_CUT_M=40, HDL_CUT_F=50,
    # Alcohol nodes — no g/day in data
    ALCOHOL_EVIDENCE="peth_or_aud",    # "peth_or_aud" | "peth_only" | "aud_only"
)

OUTCOMES = ["MASLD", "MetALD", "ALD", "Complete rule-out workup",
            "Viral hepatitis management"]

ROLE_OUT_TESTS = {   # sheet column → Test costs row
    "AMA": "Mitochondrial (M2) Antibody",
    "ANA": "Antinuclear Antibody (ANA)",
    "ASMA": "Actin Smooth Muscle Antibody (ASMA)",
    "IgG Quant": "Immunoglobulin G (IgG)",
    "Ceruloplasmin (19-39)": "Ceruloplasmin",
    "Tsat (normal 15-50)": "Iron Binding Capacity (iron, TIBC, tsat)",
    "Ferritin (5-204)": "Ferritin",
    "A1At (101-187)": "Alpha-1 Antitrypsin (A1AT)",
}

_PETH_POS = re.compile(r"peth[^,.;]*?positive", re.I)
_PETH_NEG = re.compile(r"peth[^,.;]*?negative", re.I)


# ─────────────────────────────────────────────────────────────────────────────
# Loading
# ─────────────────────────────────────────────────────────────────────────────

def _num(x):
    if pd.isna(x):
        return np.nan
    m = re.search(r"-?\d+(\.\d+)?", str(x))
    return float(m.group()) if m else np.nan


def load_update(path=DATA_PATH):
    raw = pd.read_excel(path, sheet_name=SHEET)
    raw = raw[raw["Dr Gupta Review"].notna()].reset_index(drop=True)
    col = lambda prefix: next(c for c in raw.columns if c.startswith(prefix))
    df = pd.DataFrame({
        "patient": [f"P{i+1:02d}" for i in range(len(raw))],
        "reference_raw": raw["Dr Gupta Review"].str.strip(),
        "sex": raw[col("Gender")].map({1: "F", 0: "M"}),
    })
    for name, src in [("bmi", "BMI"), ("tg", "Triglycerides"), ("ast", "AST"),
                      ("alt", "ALT"), ("hdl", "HDL"), ("sbp", "Systolic BP"),
                      ("dbp", "Diastolic BP"), ("a1c", "Latest A1C"),
                      ("cap", "Fibroscan Score (CAP)"), ("alp", "Alk Phosph"),
                      ("hld_med", "Medication for HLD (yes"),
                      ("t2dm_med", "Medication status for T2DM"),
                      ("t2dm_dx", "T2DM diagnosis"), ("htn_dx", "Hypertension diagnosis"),
                      ("hbsag", "HbsAg"), ("hcv", "HCV antibody"),
                      ("peth", "PETH"), ("aud", "AUD")]:
        df[name] = raw[col(src)].apply(_num)
    df["steatosis_grade"] = raw["Steatosis Score"]
    df["other_tests"] = raw[col("Other Tests")]
    for c in ROLE_OUT_TESTS:
        df["ordered_" + c] = raw[c].notna()
    df["reference"] = df["reference_raw"].str.lower().map(
        {"masld": "MASLD", "masld/metald": "MASLD/MetALD", "ald": "ALD"})
    return df


def load_data(xlsx=DATA_PATH, csv=CSV_PATH):
    """xlsx supplies the analysis variables (incl. T2DM/HTN diagnosis columns the
    CSV lacks); the CSV supplies study IDs and US findings.
    Rows are matched on DOB, which is unique and identically ordered in both."""
    df = load_update(xlsx)
    c = pd.read_csv(csv, dtype=str, encoding="latin-1")
    c = c[c["Dr Gupta Review"].notna()].reset_index(drop=True)
    xr = pd.read_excel(xlsx, sheet_name=SHEET)
    xr = xr[xr["Dr Gupta Review"].notna()].reset_index(drop=True)
    assert len(c) == len(df) and (pd.to_datetime(c["DOB"]).values
                                  == pd.to_datetime(xr["DOB"]).values).all()
    df["patient"] = c["Patient Identifier"].str.strip()
    col = lambda prefix: next(k for k in c.columns if k.startswith(prefix))
    df["us_nonsteatotic"] = c[col("Non-steatotic")].apply(_num)
    df["alp_elevated_labcorp"] = _labcorp_alp_flag(df["alp"])
    return df


def _labcorp_alp_flag(alp, path=ALP_PATH):
    """alk_phos.xlsx has no IDs: map each ALP value to its flag. Every value
    maps to a single flag (duplicates 113/114/134 agree), checked below."""
    a = pd.read_excel(path)
    flag_col = next(c for c in a.columns if c.startswith("Elevated alk phos"))
    alp_col = next(c for c in a.columns if c.startswith("Alk Phos"))
    assert sorted(a[alp_col].dropna()) == sorted(alp.dropna()), "ALP values differ"
    assert (a.dropna().groupby(alp_col)[flag_col].nunique() == 1).all()
    lookup = a.dropna().drop_duplicates(alp_col).set_index(alp_col)[flag_col]
    return alp.map(lookup)


# ─────────────────────────────────────────────────────────────────────────────
# Node evaluators — each returns True / False / np.nan
# ─────────────────────────────────────────────────────────────────────────────

def transaminase_uln(r, p):
    if not p["ULN_SEX_SPECIFIC"]:
        return p["ULN_UNISEX"]
    return {"F": p["ULN_F"], "M": p["ULN_M"]}.get(r.sex, p["ULN_M"])


def node_lft_eligible(r, p):
    """Asymptomatic elevation of LFTs less than 5x ULN."""
    uln = transaminase_uln(r, p)
    vals = [(r.alt, uln), (r.ast, uln)]
    if p["LFT_NODE_INCLUDES_ALP"]:
        vals.append((r.alp, p["ALP_ULN"]))
    vals = [(v, u) for v, u in vals if pd.notna(v)]
    if not vals:
        return np.nan
    if any(v > p["LFT_MULT"] * u for v, u in vals):
        return False
    if p["REQUIRE_ELEVATION"]:
        return any(v > u for v, u in vals)
    return True


def node_cholestatic(r, p):
    if p["CHOLESTATIC_RULE"] == "labcorp_flag":
        return bool(r.alp_elevated_labcorp == 1)  # missing ALP → no signal
    if pd.isna(r.alp):
        return False  # no ALP charted → no cholestatic signal to act on
    if p["CHOLESTATIC_RULE"] == "alp_2x":
        return bool(r.alp > 2 * p["ALP_ULN"]
                    and (pd.isna(r.alt) or r.alt < 2 * transaminase_uln(r, p)))
    if r.alp <= p["ALP_ULN"] or pd.isna(r.alt):
        return False
    R = (r.alt / transaminase_uln(r, p)) / (r.alp / p["ALP_ULN"])
    return bool(R < p["R_CUTOFF"])


def node_viral(r, p):
    vals = [r.hbsag, r.hcv]
    if all(pd.isna(v) for v in vals):
        return np.nan
    return any(v == 1 for v in vals if pd.notna(v))


def node_family_hx(r, p):
    v = p["FAMILY_HX_MISSING_AS"]
    return np.nan if v is None else v


def node_ultrasound(r, p):
    if p["USE_US_COLUMN"] and pd.notna(r.us_nonsteatotic):
        return bool(r.us_nonsteatotic == 1)
    v = p["ULTRASOUND_MISSING_AS"]
    return np.nan if v is None else v


def node_elastography(r, p):
    grade = r.steatosis_grade
    if pd.notna(r.cap) and r.cap >= p["CAP_STEATOSIS_THRESHOLD"]:
        return True
    if p["USE_STEATOSIS_GRADE"] and pd.notna(grade) and re.search(r"S[1-3]", str(grade)):
        return True
    if pd.notna(r.cap) or pd.notna(grade):
        return False
    return np.nan


def cardiometabolic_criteria(r, p):
    hdl_cut = p["HDL_CUT_F"] if r.sex == "F" else p["HDL_CUT_M"]
    return {
        "crit_bmi": r.bmi >= p["BMI_CUT"] if pd.notna(r.bmi) else np.nan,
        "crit_glyc": (r.t2dm_dx == 1 or r.t2dm_med == 1
                      or (pd.notna(r.a1c) and r.a1c >= p["A1C_CUT"])),
        "crit_bp": (r.htn_dx == 1 or (pd.notna(r.sbp) and r.sbp >= p["SBP_CUT"])
                    or (pd.notna(r.dbp) and r.dbp >= p["DBP_CUT"])),
        "crit_tg": r.hld_med == 1 or (pd.notna(r.tg) and r.tg >= p["TG_CUT"]),
        "crit_hdl": r.hld_med == 1 or (pd.notna(r.hdl) and r.hdl <= hdl_cut),
    }


def node_cardiometabolic(r, p):
    c = cardiometabolic_criteria(r, p)
    if any(v is True or v == 1 for v in c.values()):
        return True
    if any(pd.isna(v) for v in c.values()):
        return np.nan
    return False


def peth_result(r):
    if pd.notna(r.peth):
        return bool(r.peth == 1)
    txt = r.other_tests
    if pd.notna(txt):
        if _PETH_POS.search(str(txt)):
            return True
        if _PETH_NEG.search(str(txt)):
            return False
    return np.nan


def node_alcohol(r, p):
    """Proxy for both alcohol nodes (no g/day recorded)."""
    peth = peth_result(r)
    aud = np.nan if pd.isna(r.aud) else bool(r.aud == 1)
    mode = p["ALCOHOL_EVIDENCE"]
    srcs = {"peth_or_aud": [peth, aud], "peth_only": [peth], "aud_only": [aud]}[mode]
    if any(v is True for v in srcs):
        return True
    if any(v is False for v in srcs):
        return False
    return np.nan


# ─────────────────────────────────────────────────────────────────────────────
# Traversal
# ─────────────────────────────────────────────────────────────────────────────

RULE_OUT = "Complete rule-out workup"


def classify_row(r, p):
    path = []

    def step(name, fn):
        v = fn(r, p)
        path.append(f"{name}={'?' if pd.isna(v) else ('Y' if v else 'N')}")
        return v

    def done(outcome):
        return outcome, " → ".join(path)

    seq = [  # (label, fn, outcome-if-True, outcome-if-False); None = continue
        ("LFT<=5xULN",   node_lft_eligible,  None,                         RULE_OUT),
        ("Cholestatic", node_cholestatic,   RULE_OUT,                     None),
        ("HBV/HCV",     node_viral,         "Viral hepatitis management", None),
        ("FamHx",       node_family_hx,     RULE_OUT,                     None),
        ("US non-SLD",  node_ultrasound,    RULE_OUT,                     None),
        ("Elasto SLD",  node_elastography,  None,                         RULE_OUT),
    ]
    for label, fn, if_yes, if_no in seq:
        v = step(label, fn)
        if pd.isna(v):
            return done(f"Unresolved: {label}")
        nxt = if_yes if v else if_no
        if nxt:
            return done(nxt)

    cm = step("CardioMet", node_cardiometabolic)
    if pd.isna(cm):
        return done("Unresolved: CardioMet")
    alc = step("Alcohol", node_alcohol)
    if pd.isna(alc):
        return done("Unresolved: Alcohol")
    if cm:
        return done("MetALD" if alc else "MASLD")
    return done("ALD" if alc else RULE_OUT)


def apply_flowchart(df, params=None):
    p = {**FLOW_PARAMS, **(params or {})}
    df = df.copy()
    crit = df.apply(lambda r: pd.Series(cardiometabolic_criteria(r, p)), axis=1)
    df = pd.concat([df, crit.astype(float)], axis=1)
    df["n_cardiomet"] = crit.astype(float).sum(axis=1)
    df["peth_resolved"] = df.apply(peth_result, axis=1)
    res = df.apply(lambda r: classify_row(r, p), axis=1, result_type="expand")
    df["fc_outcome"], df["fc_path"] = res[0], res[1]
    df["concordant"] = df.apply(_concordant, axis=1)
    return df


def _concordant(r):
    ok = {"MASLD": {"MASLD"}, "MASLD/MetALD": {"MASLD", "MetALD"}, "ALD": {"ALD"}}
    return r.fc_outcome in ok.get(r.reference, set())


# ─────────────────────────────────────────────────────────────────────────────
# Costs
# ─────────────────────────────────────────────────────────────────────────────

def load_costs(path=DATA_PATH):
    c = pd.read_excel(path, sheet_name="Test costs")
    return dict(zip(c["Test"].str.strip(), c["Cost of test"]))


def add_costs(df, costs):
    df = df.copy()
    per_test = {col: costs[name] for col, name in ROLE_OUT_TESTS.items()}
    df["ruleout_cost_actual"] = sum(df["ordered_" + c] * v for c, v in per_test.items())
    direct = df["fc_outcome"].isin(["MASLD", "MetALD", "ALD"])
    df["ruleout_cost_avoidable"] = np.where(direct, df["ruleout_cost_actual"], 0.0)
    return df


SCENARIOS = {
    "A. Primary (cholestatic = LabCorp age/sex ALP flag)": {},
    "B. Previous: ALP ratio (R-factor) cholestatic": {"CHOLESTATIC_RULE": "r_factor"},
    "C. ALP >2x ULN cholestatic": {"CHOLESTATIC_RULE": "alp_2x"},
    "D. A + CAP cut-off 248 dB/m": {"CAP_STEATOSIS_THRESHOLD": 248},
    "E. A + alcohol = PEth only": {"ALCOHOL_EVIDENCE": "peth_only"},
}


def main():
    import os
    os.makedirs(OUT_DIR, exist_ok=True)
    pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_rows", 100)
    base = load_data()
    costs = load_costs()

    rows, per_patient = [], {}
    for name, params in SCENARIOS.items():
        d = add_costs(apply_flowchart(base, params), costs)
        per_patient[name] = d
        vc = d["fc_outcome"].value_counts()
        rows.append({
            "scenario": name,
            **{o: int(vc.get(o, 0)) for o in OUTCOMES},
            "Unresolved": int(d["fc_outcome"].str.startswith("Unresolved").sum()),
            "concordant_n": int(d["concordant"].sum()),
            "concordant_pct": round(100 * d["concordant"].mean(), 1),
            "ruleout_cost_actual": round(d["ruleout_cost_actual"].sum(), 2),
            "ruleout_cost_avoidable": round(d["ruleout_cost_avoidable"].sum(), 2),
        })
    summary = pd.DataFrame(rows)

    primary = per_patient["A. Primary (cholestatic = LabCorp age/sex ALP flag)"]
    keep = ["patient", "reference", "fc_outcome", "concordant", "fc_path",
            "alt", "ast", "alp", "alp_elevated_labcorp", "us_nonsteatotic", "cap", "steatosis_grade", "n_cardiomet",
            "peth", "peth_resolved", "aud", "ruleout_cost_actual"]
    wide = primary[keep].copy()
    for name, d in per_patient.items():
        wide["outcome_" + name.split(".")[0]] = d["fc_outcome"].values

    summary.to_csv(f"{OUT_DIR}/flowchart_v2_scenario_summary.csv", index=False)
    wide.to_csv(f"{OUT_DIR}/flowchart_v2_patient_paths.csv", index=False)
    for name, d in per_patient.items():
        pd.crosstab(d["reference"], d["fc_outcome"], margins=True).to_csv(
            f"{OUT_DIR}/flowchart_v2_confusion_{name.split('.')[0]}.csv")

    print(summary.T.to_string())
    for name in ["A. Primary (cholestatic = LabCorp age/sex ALP flag)", "B. Previous: ALP ratio (R-factor) cholestatic"]:
        print(f"\n── Confusion: {name}")
        print(pd.crosstab(per_patient[name]["reference"],
                          per_patient[name]["fc_outcome"], margins=True))
    print("\n── Per-patient (primary + scenario outcomes)")
    print(wide.drop(columns=["peth", "aud", "ruleout_cost_actual"]).to_string(index=False))

    # data-quality notes
    conflict = base[base.apply(lambda r: bool(
        pd.notna(r.peth) and pd.notna(r.other_tests)
        and ((r.peth == 0 and _PETH_POS.search(str(r.other_tests)))
             or (r.peth == 1 and _PETH_NEG.search(str(r.other_tests))))), axis=1)]
    print("\n── PEth column vs free-text conflicts:",
          ", ".join(conflict["patient"]) or "none")


if __name__ == "__main__":
    main()
