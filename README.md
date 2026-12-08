# EHHOP Liver Clinic: Targeted Work-up Evaluation

## What this analysis asks

Most patients referred to the EHHOP liver clinic have fatty liver disease caused by metabolic risk factors (MASLD), alcohol (ALD), or both (MetALD). Even so, many receive the full panel of tests that rules out other liver diseases (autoimmune, Wilson disease, hemochromatosis, and others). That panel is costly for an uninsured population and seldom changes management.

We designed a revised workflow that:
- gives patients with a clear metabolic or alcohol-related picture a diagnosis directly, without the full panel;
- sends patients with warning signs for another liver disease to the full work-up.

We tested it retrospectively on **30 consecutive clinic patients** (11/2022–5/2025). We ran each patient's chart data through the workflow and compared the result with the diagnosis a hepatologist assigned on chart review.

The main question was: **when the workflow calls a patient MASLD, is it right, and how many MASLD patients does it catch?** Distinguishing MetALD from ALD was a secondary concern, because the clinical action is similar (alcohol cessation plus lifestyle change).

## How each step of the workflow was applied to the charts

Patients move through the questions in order and stop at the first one that sends them somewhere.

| Step | Question | How it was judged from the chart | If met |
|---|---|---|---|
| 1 | Are liver enzymes more than 5× the upper limit of normal? | ALT or AST above 125 U/L (women) or 165 U/L (men), or ALP above 630 U/L. See below. | Full work-up |
| 2 | Is there suspicion of cholestatic liver disease? | ALP above LabCorp's age- and sex-specific reference range. | Full work-up |
| 3 | Does HBV/HCV testing show infection? | Positive HBsAg or HCV antibody. | Viral hepatitis care |
| 4 | Is there a family history of non-fatty liver disease? | Not recorded in the charts, so assumed absent for everyone. | Full work-up |
| 5 | Does ultrasound show non-fatty abnormalities? | Chart reviewer's note of non-steatotic ultrasound findings. | Full work-up |
| 6 | Does elastography show fat? | Fibroscan CAP ≥ 275 dB/m or a recorded steatosis grade of S1–S3. **If not**, the patient goes to the full work-up. | Continue |
| 7 | Is there at least one cardiometabolic risk factor? | Any one of the 2023 MASLD criteria:<ul><li>BMI ≥ 25</li><li>A1c ≥ 5.7%, diabetes, or a diabetes medication</li><li>BP ≥ 130/85 or hypertension</li><li>Triglycerides ≥ 150 mg/dL or a lipid medication</li><li>HDL ≤ 40 mg/dL (men) or ≤ 50 mg/dL (women)</li></ul> | Step 8 |
| 8 | Is there significant alcohol use? | Positive PEth or a documented alcohol use disorder. See below. | Yes → **MetALD**<br>No → **MASLD** |

In the flowchart, a patient with **no** cardiometabolic risk factor and heavy drinking is labelled ALD. Every patient in this cohort had at least one risk factor, so none reached that branch.

If a patient was missing the information needed to answer a step, they were recorded as **unresolved** at that step rather than guessed.

### What "5× the upper limit of normal" means here

| Test | Upper limit of normal | 5× threshold |
|---|---|---|
| ALT and AST | 25 U/L in women, 33 U/L in men | above 125 U/L (women), above 165 U/L (men) |
| ALP | 126 U/L | above 630 U/L |

- The ALT limits are the sex-specific values recommended by the American College of Gastroenterology. We applied the same limits to AST.
- The ALP limit is the upper end of the lab's standard reference range.
- In practice, no patient approached 5× on AST or ALP. The two patients sent to the full work-up at step 1 exceeded the threshold on ALT alone.

### How alcohol use was judged (PEth)

- **PEth was recorded only as positive or negative**, not as a concentration in ng/mL.
- **Grams of alcohol per day were not recorded.**
- As a result, the flowchart's intake thresholds (20–50 g/day for women and 30–60 g/day for men for MetALD; more for ALD) could not be applied directly.
- Instead, **significant alcohol use** meant a **positive PEth or a documented alcohol use disorder**. Where the PEth field was blank, the result was taken from the clinical note.
- Because this measure says nothing about how much a patient drinks, it cannot separate MetALD from ALD. This is one reason the analysis focuses on MASLD.

## What happens in the full work-up

For patients the workflow sends to the full work-up, we then applied the clinic's full work-up diagram using the results already in the chart. The diagram screens for each condition in the table below.

| Condition | Tests |
|---|---|
| Hepatitis C | HCV antibody, with reflex RNA |
| Hepatitis B | HBsAg |
| Autoimmune hepatitis | ANA, IgG, smooth muscle antibody |
| Primary biliary cholangitis | Mitochondrial (AMA) antibody |
| Hemochromatosis | Transferrin saturation, ferritin |
| Wilson disease | Ceruloplasmin |
| Alpha-1 antitrypsin deficiency | A1AT level |
| Alcohol-related liver disease | PEth |

- If all screens are negative, the patient is diagnosed with MASLD.
- Each patient was then staged for cirrhosis by Fibroscan: liver stiffness ≥ 15 kPa (Baveno VII), or the charted cirrhosis status if no Fibroscan was done.

**Caution:** the chart abstraction recorded each test only as "abnormal" or "normal", without direction. A low ferritin, for example, looks the same as a high one. Abnormal screens therefore need checking against the actual values.

## Results in brief

**Where the 30 patients went:**

| Workflow outcome | Patients |
|---|---|
| MASLD | 12 |
| MetALD | 7 |
| Full work-up | 10 |
| Unresolved (no hepatitis B/C result on file) | 1 |

**How the workflow compared with the hepatologist:**
- **When the workflow said MASLD, it was right every time.** The hepatologist agreed in all 12 cases (95% CI 76–100%).
- **The workflow caught 12 of the 19 patients the hepatologist called MASLD (63%; 95% CI 41–81%).** Most of the rest were sent to the full work-up, mainly because of a mildly elevated age/sex-adjusted ALP.
- **Of the 10 patients sent to the full work-up**, 2 went because of markedly elevated ALT and 8 because of an elevated ALP.
- **Testing costs:** about $9,500 of the $15,400 (62%) spent on rule-out testing in this cohort went to patients the workflow would have diagnosed directly.

## Important limitations

- **Every patient in this cohort turned out to have fatty liver disease.** The analysis therefore shows how safely the workflow labels fatty liver, but not how well it would catch a different liver disease.
- The hepatologist reviewed the same chart information the workflow used, which may make the two agree more often than they otherwise would.
- Family history and quantitative alcohol intake were not recorded.
- This is a small, single-site cohort from a free clinic.

## About this repository

This repository contains the analysis code and summary-level tables and figures only. **No patient-level data are shared.**
