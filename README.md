# EHHOP Liver Clinic: Targeted Work-up Evaluation

This repository contains the analysis code for a retrospective chart review at the East Harlem Health Outreach Partnership (EHHOP) liver clinic. The review evaluates a revised diagnostic workflow for suspected steatotic liver disease (SLD), applied to 30 consecutive clinic patients.

The workflow aims to send patients with a likely metabolic or alcohol-related cause down a shorter, cheaper path, and to reserve the full rule-out panel for patients with features that suggest another liver disease.

> **No patient-level data are included.** The chart abstraction spreadsheets, the ALP reference-flag file and all per-patient output tables are excluded by `.gitignore`. Only the code, aggregate tables and figures are published.

## Contents

| File | Purpose |
|---|---|
| `flowchart_v2.py` | Encodes the revised workflow and runs it on every patient for the primary analysis and the sensitivity scenarios. Writes the scenario summary, confusion matrices and per-patient paths. |
| `workup_v2.py` | Runs the patients routed to the full work-up through the full work-up diagram (non-SLD panels, then Fibroscan staging). |
| `plot_flowchart_outcomes.py` | Pie-of-pie chart: workflow outcomes, with the full work-up wedge broken out by reviewer diagnosis. |
| `plot_flowchart_sankey.py` | Three-layer Sankey plot: workflow outcome → diagnosis after full work-up → physician review. |
| `outputs/tables/flowchart_v2_scenario_summary.csv` | Outcome counts, agreement with the reviewer and rule-out costs for each scenario. |
| `outputs/tables/flowchart_v2_confusion_{A-E}.csv` | Workflow outcome × reviewer diagnosis cross-tabulations. |
| `outputs/figures/` | Rendered figures. |

### Required input files (not in repository)

| Expected path | Contents |
|---|---|
| `EHHOP_CHARTS_liver_update.xlsx` (sheet `Cleaned limited variables`) | Main analysis variables, reviewer diagnosis and a `Test costs` sheet |
| `EHHOP_CHARTS_liver(Limited variables).csv` | Study IDs (`Liver_xxx`) and the `Non-steatotic ulstrasound findings` column |
| `alk_phos.xlsx` | `Elevated alk phos by lab corp age/sex standard` flag for each ALP value |

The rows of the xlsx and the CSV are aligned by date of birth. The script asserts that both files list patients in the same order. The ALP flag is joined on the ALP value, and the script asserts that the two value sets match exactly.

## Running

```bash
python -m venv masld_env && masld_env/bin/pip install -r requirements.txt
masld_env/bin/python flowchart_v2.py          # primary analysis + scenarios
masld_env/bin/python workup_v2.py             # full work-up simulation
masld_env/bin/python plot_flowchart_outcomes.py
masld_env/bin/python plot_flowchart_sankey.py
```

All thresholds are set in `FLOW_PARAMS` at the top of `flowchart_v2.py`. Sensitivity scenarios override these settings through the `SCENARIOS` dictionary.

## Reference standard

The reference standard is the diagnosis assigned on chart review by a hepatologist (column `Dr Gupta Review`): **MASLD**, **MASLD/MetALD** (the reviewer's combined label) or **ALD**.

The primary metrics focus on MASLD:
- **MASLD PPV:** the share of workflow-labelled MASLD patients whom the reviewer also called MASLD.
- **MASLD sensitivity:** the share of reviewer-labelled MASLD patients whom the workflow labelled MASLD.

Confidence intervals are Wilson score intervals.

For overall agreement, a workflow label of MASLD or MetALD counts as concordant with a reviewer label of "MASLD/MetALD".

## How each box of the revised workflow is encoded

Every box (node) returns **Yes**, **No** or **missing**. A patient whose path reaches a missing value stops at that box with the outcome `Unresolved: <box>`, unless a parameter specifies a default.

| # | Box | Encoding in practice | Yes → |
|---|---|---|---|
| 1 | **Asymptomatic LFT elevation < 5× ULN** | ALT, AST and ALP are checked against 5× their upper limit of normal (ULN); see [5× ULN](#5-upper-limit-of-normal). Any value strictly above 5× ULN sends the patient to the full work-up. Patients with normal LFTs continue down the workflow (`REQUIRE_ELEVATION=False`). | continue |
| 2 | **Suspicion of cholestatic disease** | ALP is flagged high by the LabCorp age/sex-specific reference range (`alk_phos.xlsx`). A missing ALP counts as no signal. | Full work-up |
| 3 | **HBV/HCV infection** | `HbsAg` = 1 or `HCV antibody` = 1. If both tests are missing, the patient is Unresolved. | Viral hepatitis management |
| 4 | **Family history of non-steatotic liver disease** | Not abstracted, so it is set to No for everyone (`FAMILY_HX_MISSING_AS=False`). | Full work-up |
| 5 | **Non-steatotic abnormal ultrasound findings** | CSV column `Non-steatotic ulstrasound findings` = 1. A blank means no finding was documented, which counts as No. | Full work-up |
| 6 | **Elastography shows steatosis** | Fibroscan CAP ≥ 275 dB/m **or** a charted steatosis grade of S1–S3. A No at this box sends the patient to the full work-up; if both values are missing, the patient is Unresolved. | continue |
| 7 | **≥ 1 cardiometabolic risk factor** (2023 multisociety Delphi criteria) | At least one of: BMI ≥ 25; A1c ≥ 5.7%, a T2DM diagnosis or T2DM medication; BP ≥ 130/85 or a hypertension diagnosis; TG ≥ 150 mg/dL or lipid medication; HDL ≤ 40 mg/dL (men) or ≤ 50 mg/dL (women), or lipid medication. | Alcohol box |
| 8a | **Significant alcohol use** (cardiometabolic Yes branch) | Alcohol proxy (see [Alcohol / PEth](#alcohol-and-peth)). Yes → **MetALD**; No → **MASLD**. | |
| 8b | **Heavy alcohol use** (cardiometabolic No branch) | Same proxy. Yes → **ALD**; No → full work-up. Every patient in this cohort met ≥ 1 cardiometabolic criterion, so no patient reached this box. | |

Each patient's path is recorded as a string, for example `LFT<=5xULN=Y → Cholestatic=N → HBV/HCV=N → FamHx=N → US non-SLD=N → Elasto SLD=Y → CardioMet=Y → Alcohol=N`.

### 5× upper limit of normal

| Test | ULN (women) | ULN (men) | Full work-up if, women | Full work-up if, men |
|---|---|---|---|---|
| ALT | 25 U/L | 33 U/L | > 125 U/L | > 165 U/L |
| AST | 25 U/L | 33 U/L | > 125 U/L | > 165 U/L |
| ALP | 126 U/L | 126 U/L | > 630 U/L | > 630 U/L |

- The ALT limits of 25/33 U/L are the sex-specific values from the ACG guideline. The same limits are applied to AST.
- The ALP limit is the upper end of the abstraction sheet's reference range (38–126 U/L).
- The comparison is strict (`>`).
- ALP enters the workflow mainly through box 2. No patient in this cohort came close to 5× its ULN.

### Alcohol and PEth

- **PEth is binary in this dataset, not ng/mL.** The `PETH` column is coded 1 = positive and 0 = negative. No concentrations were abstracted. Where the column is blank, the script reads the free-text "Other Tests" field for "PEth … positive/negative". If the two sources disagree, the column is used.
- **AUD** is a binary chart flag for a documented alcohol use disorder.
- **No intake in g/day was recorded.** As a result, the g/day thresholds in the flowchart (20–50 g/day for women and 30–60 g/day for men for MetALD; above that for ALD) cannot be applied directly.
- **The primary analysis uses a proxy:** significant alcohol use = PEth positive **or** AUD = 1 (`ALCOHOL_EVIDENCE="peth_or_aud"`).
- Because this proxy has no measure of quantity, it cannot separate MetALD from ALD by intake.

## Sensitivity scenarios (`flowchart_v2.py`)

| Scenario | Change from primary |
|---|---|
| A. Primary | Cholestatic = LabCorp age/sex ALP flag |
| B | Cholestatic = ALP > ULN and R-factor < 2, where R = (ALT/ULN) ÷ (ALP/ULN) |
| C | Cholestatic = ALP > 2× ULN with ALT < 2× ULN |
| D | CAP cut-off 248 dB/m |
| E | Alcohol proxy = PEth only (AUD ignored) |

### Costs

Rule-out spend is the sum, for each patient, of the costs of the non-SLD tests actually ordered (AMA, ANA, ASMA, IgG, ceruloplasmin, iron studies, ferritin and A1AT), priced from the `Test costs` sheet. "Avoidable" spend is the spend on patients to whom the workflow assigns MASLD, MetALD or ALD directly. Patients who are Unresolved or sent to the full work-up are not counted.

## Full work-up simulation (`workup_v2.py`)

This step applies only to the patients whom scenario A routes to the full work-up. It works from the abnormal (1) / normal (0) flags in the abstraction sheet.

| Panel | Tests |
|---|---|
| HCV | HCV antibody (reflex RNA) |
| HBV | HBsAg |
| Autoimmune hepatitis | ANA, IgG, ASMA |
| PBC | AMA |
| Hemochromatosis | Transferrin saturation, ferritin |
| Wilson disease | Ceruloplasmin |
| A1AT deficiency | A1AT |
| ALD | PEth positive (AUD not used, `ALCOHOL_FROM_AUD=False`) |

Rules:
- A panel is **positive** if any of its tests is flagged abnormal.
- A panel is **not ruled out** if a component was never tested and none of its tests are abnormal.
- Otherwise the panel is **negative**.

Each patient receives one outcome, taken from the first rule that applies:

| Order | Condition | Outcome |
|---|---|---|
| 1 | Any non-SLD panel is positive | Positive non-SLD screen |
| 2 | Otherwise, PEth is positive | ALD |
| 3 | Otherwise, any panel is not ruled out | MASLD (incomplete rule-out) |
| 4 | All panels negative | MASLD |

**Cirrhosis staging:** Fibroscan liver stiffness ≥ 15 kPa (Baveno VII). If there was no Fibroscan, the charted cirrhosis Y/N is used.

**Limitation:** the abnormal flags in the abstraction sheet do not record direction. A *low* ferritin, for example, is flagged the same as a high one. Positive screens should therefore be confirmed against raw values before they are interpreted.

## Cohort and limitations

- The cohort is the 30 consecutive patients seen in the liver clinic between 11/2022 and 5/2025. All 30 had SLD on review.
- Because no patient had a non-SLD liver disease, the analysis cannot estimate how well the workflow detects one (spectrum limitation).
- The reviewer had access to the same chart data used by the workflow, which may inflate agreement (incorporation bias).
- Family history was not abstracted, and alcohol intake is available only as the binary proxies described above.
