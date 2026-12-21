# Smart Triage: a rule-based Emergency Severity Index decision-support and short-horizon arrival-forecasting laboratory prototype evaluated on synthetic emergency department data

**Mohammad Parsa Sohrabi**  
Parsa International Group, Istanbul, Turkey  
Corresponding author: oil.ms.sohrabi@gmail.com

> Status: laboratory prototype (TRL 4), synthetic data only - submitted manuscript draft for *Intelligence-Based Medicine*. No clinical validation is claimed.

## Abstract

**Background.** Emergency department (ED) crowding and nurse-dependent triage motivate transparent decision support and short-term visibility of incoming demand. The Emergency Severity Index (ESI) is widely used for five-level acuity assignment, and hourly arrival forecasting can inform staffing, but the two capabilities are rarely built and evaluated together as a reproducible whole.

**Objective.** To document the design and laboratory-stage (technology readiness level, TRL 4) validation of Smart Triage, an open software prototype that combines rule-based ESI decision support with human-readable reason strings, waiting-time alerts, and 1-6 hour arrival forecasting, and to evaluate it against pre-specified engineering acceptance criteria on synthetic data.

**Methods.** A deterministic generator produced 3,000 synthetic ED patients per seed across three seeds (9,000 total); a latent severity variable drove vital signs, complaints, and expected resource use. ESI workflow rules generated suggestions with reason strings; reference labels came from the same rule family on noise-free inputs, while observed inputs added simulated measurement noise and resource misestimation. Hourly arrivals were simulated over 60 days per seed, and a profile-based forecaster produced 1-6 hour forecasts at three daily origins against a same-hour-yesterday baseline. Acceptance criteria: within-one-level agreement >= 0.97, exact agreement >= 0.75, undertriage rate <= 0.05, forecast mean absolute error (MAE) gain >= 0.10.

**Results.** All criteria were met on all seeds. Mean within-one-level agreement was 0.9937 (SD 0.0024; range 0.9910-0.9957), exact agreement 0.9252 (SD 0.0039; 0.9217-0.9293), and undertriage 0.0132 (SD 0.0039; 0.0090-0.0166); every undertriage event involved a reference ESI-2 patient suggested as ESI 3-4. Exploratory overtriage was 0.0336 (SD 0.0022). Forecast MAE was reduced by a mean gain of 0.2585 (SD 0.0072) relative to the baseline, declining from 0.31 at 1 hour to 0.23 at 6 hours ahead.

**Conclusions.** The prototype met its internal engineering criteria on every seed, with an auditable reason string attached to every suggestion. Because reference labels are rule-derived, the agreement quantifies internal consistency, not clinical validity. Independent clinician-labelled evaluation and prospective shadow-mode testing remain required before any clinical claim; the system remains a laboratory prototype and supports, but never replaces, clinician judgement.

**Keywords:** emergency triage; Emergency Severity Index; clinical decision support; arrival forecasting; emergency department crowding; synthetic data

## 1. Introduction

Emergency departments (EDs) operate under sustained pressure in health systems worldwide. Crowding arises from the interaction of input, throughput, and output factors, and is associated with treatment delays, adverse outcomes, and strained staff [1]. Systematic reviews document the breadth of causes and consequences of ED crowding, including increased waiting times, left-without-being-seen events, and compromised quality of care [2,3]. Because crowding is partly driven by predictable variation in patient arrivals, operational planning benefits from reliable, short-term visibility of incoming demand.

Triage is the first clinical decision every ED patient encounters. The Emergency Severity Index (ESI) is a five-level instrument that sorts patients by both clinical urgency and expected resource needs, and it is among the most widely adopted triage algorithms [4]. ESI versions have shown good inter-rater reliability and validity against resource use and admission outcomes [5,6], and its current implementation is maintained in a dedicated handbook [7]. Nevertheless, triage remains dependent on individual nurse judgement under time pressure. Errors in the dangerous direction, undertriage, in which an ESI level 1-2 patient is assigned a lower-acuity level 3-5, are the principal safety concern; for example, a large contemporary study found that ESI version 4 undertriaged a substantial share of high-acuity paediatric presentations [8].

Clinical decision support systems (CDSS) can assist such judgement, and their adoption depends strongly on trust and interpretability [9,10]. Surveys of frontline clinicians in acute care settings indicate that explanations are most useful when they are case-specific, actionable, and tailored to clinical end use [11]. Explicit, rule-based decision logic offers a particularly transparent form of explanation: every suggestion can be traced to named criteria, which supports review by clinical governance and makes failure modes inspectable, in contrast to many opaque machine-learning approaches.

In parallel, a substantial literature supports forecasting ED demand. Daily patient volumes can be predicted accurately from calendar and historical features [12], models of crowding have been studied since at least the 2000s [13], and recent work has moved to hourly, probabilistic forecasts that align with operational decision windows [14]. Short horizons of one to six hours are directly actionable: they inform shift staffing, bed preparation, and the prioritisation of waiting patients.

These two capabilities, acuity support and demand visibility, are usually studied separately, and open implementations that combine them with explicit safety metrics and honest scope statements are rare. This article documents Smart Triage, a reproducible software module (inno-medical-triage, version 0.4.0) that integrates rule-based ESI suggestions with human-readable reason strings, waiting-time alerts, and hourly arrival forecasts for horizons of one to six hours. Its contributions are: (i) a documented, open implementation of the three components with a reproducible evaluation harness; (ii) a pre-specified set of engineering acceptance criteria evaluated across three independent synthetic-data seeds; (iii) an explicit, quantified separation between internal rule consistency and clinical validity; and (iv) a reproducibility package with continuous integration. The prototype is deliberately positioned at technology readiness level (TRL) 4, that is, component validation in a laboratory environment on synthetic data only [15]; it is not clinically validated, and no claim of clinical benefit is made.

## 2. Methods

### 2.1. Study design and scope

This is a laboratory study of a software prototype, reported in accordance with the actual scope of the implementation. The system was designed to level 4 of the TRL scale [15]: components (data generation, decision rules, alerts, forecaster) are validated in a laboratory environment with automated tests and pre-specified acceptance criteria, using synthetic data only. No patient data, records, charts, or clinical processes were used at any stage. All acceptance thresholds reported below are engineering criteria chosen for component testing; they are not clinical performance standards, and they do not substitute for clinical validation.

### 2.2. System architecture

Smart Triage comprises three modules (Figure 1). The data module generates deterministic synthetic patients and hourly arrival series from a random seed. The decision-support module computes a suggested ESI level with reason strings (suggest_level) and flags patients waiting beyond level-specific limits (waiting_alerts). The forecasting module simulates hourly arrivals (arrivals) and produces 1-6 hour forecasts (forecast_arrivals). A command-line harness runs data generation (generate), the TRL-4 validation suite (validate), and a demonstration case (demo). The implementation is written in Python 3.12 with NumPy as the sole runtime dependency. Every output is a suggestion; the final clinical decision rests with the treating clinician.

![Figure](fig4_architecture.png)
*Figure 1. Smart Triage architecture and evaluation flow on synthetic data. Three modules (synthetic data generation, triage decision support, arrival forecasting) feed two evaluation branches; acceptance criteria are engineering thresholds, and the reference path (dashed) derives labels from the same rule family.*

### 2.3. Synthetic patient data generation

Patients are generated deterministically from a latent severity variable s drawn uniformly on (0,1). Severity drives all clinical variables: heart rate as Normal(85 + 70 s³, 10²) beats/min, respiratory rate as Normal(16 + 18 s³, 2²) breaths/min, systolic blood pressure as Normal(125 − 55 s³, 10²) mmHg, oxygen saturation as min(100, Normal(98 − 14 s³, 1.5²)) %, Glasgow Coma Scale as clip(round(15 − 16 s⁴ u), 3, 15) with u uniform on (0,1), pain as clip(Normal(3 + 5 s, 1.5), 0, 10), and expected number of ESI resources as clip(round(Normal(0.4 + 3 s, 0.7)), 0, 3). Age is drawn uniformly from 1 to 89 years. The presenting complaint is drawn from 14 categories: six high-risk complaints (chest_pain, stroke_signs, sepsis_suspected, overdose, severe_bleeding, suicidal) with combined probability 0.25, and eight low-risk complaints with combined probability 0.75. Immediate life-saving need is flagged when s > 0.985. Table 2 summarises the generation process. The observed inputs that stand in for nurse-entered data are the true values with additive measurement noise (heart rate SD 3, respiratory rate SD 1, systolic blood pressure SD 4, oxygen saturation SD 0.8 capped at 100), pain perturbed by a random integer in {−1, 0, 1}, and expected resources perturbed by ±1 with probability 0.15, all clipped to valid ranges.

**Table 2. Synthetic patient generation (per seed: 3,000 patients; latent severity s uniform on (0,1)).**

| Variable | Generation model | Range / notes |
|---|---|---|
| Latent severity s | Uniform(0,1) | Drives all clinical variables |
| Age | Integer, Uniform(1, 89) years | Child rule threshold: age < 8 |
| Heart rate (beats/min) | Normal(85 + 70 s³, 10²) | Observed: + Normal(0, 3²) |
| Respiratory rate (breaths/min) | Normal(16 + 18 s³, 2²) | Observed: + Normal(0, 1²) |
| Systolic blood pressure (mmHg) | Normal(125 − 55 s³, 10²) | Observed: + Normal(0, 4²) |
| Oxygen saturation (%) | min(100, Normal(98 − 14 s³, 1.5²)) | Observed: + Normal(0, 0.8²), cap 100 |
| Glasgow Coma Scale | clip(round(15 − 16 s⁴ u), 3, 15), u ~ Uniform(0,1) | No added noise |
| Pain (0-10) | clip(Normal(3 + 5 s, 1.5), 0, 10) | Observed: + integer in {−1, 0, 1} |
| Expected ESI resources (0-3) | clip(round(Normal(0.4 + 3 s, 0.7)), 0, 3) | Observed: ±1 with probability 0.15 |
| Complaint | 6 high-risk categories, combined p = 0.25; 8 low-risk categories, combined p = 0.75 | 14 categories in total |
| Life-saving need | Flagged if s > 0.985 | Forces ESI level 1 |

*Normal(μ, σ²) notation: mean μ, variance σ². Observed inputs represent what the nurse would enter.*

### 2.4. ESI decision-support rules

The suggest_level function implements a simplified, ordered approximation of the published ESI workflow [7]. Level 1 is returned when an immediate life-saving intervention is indicated, modelled as a flagged life-saving need, Glasgow Coma Scale <= 8, oxygen saturation < 85%, or systolic blood pressure < 70 mmHg. Otherwise, the patient is assigned to level 2 when any of the following holds: a high-risk presenting complaint; vital signs in the danger zone (heart rate > 130 beats/min and respiratory rate > 30 breaths/min for adults, with higher child limits of 160 and 40 for patients younger than 8 years; oxygen saturation < 92%; or systolic blood pressure < 90 mmHg); altered level of consciousness (Glasgow Coma Scale <= 13); or severe pain (>= 8 of 10). Remaining patients are assigned by expected resource count: two or more resources to level 3, exactly one to level 4, and none to level 5. A level-3 patient with borderline vital signs (heart rate > 100 beats/min, respiratory rate > 20 breaths/min, or oxygen saturation < 94%) receives an appended up-triage hint. This rule set is intentionally coarse: the resource axis uses a 0-3 scale rather than the full ESI resource inventory, and the criteria do not cover the complete handbook logic. The implementation is a laboratory approximation, not a reimplementation of the certified ESI algorithm.

### 2.5. Reference label generation

Reference ESI levels are generated by applying the same rule family (Section 2.4) to the noise-free patient values. This design makes evaluation fully deterministic and reproducible, and it deliberately models an idealised expert who applies the rules perfectly on perfectly measured data. The direct consequence is methodological circularity: agreement between suggestions and reference labels quantifies the robustness of the rules to input noise, not agreement with independent clinical judgement. All agreement metrics in this article must be read as internal-consistency measures. No clinician-assigned reference standard was used, and none is claimed.

### 2.6. Explanation and reason-string generation

Every decision branch appends one or more human-readable reason strings, for example "high-risk complaint: chest_pain" or "altered level of consciousness". Resource-based assignments carry the reason "expected resources: N" with the estimated count, and level-3 patients with borderline vital signs receive the hint "consider up-triage: borderline vital signs". A unit test asserts that every suggestion for every generated patient carries at least one reason, so the explanation set is never empty. Reason strings are returned verbatim by the implementation and are reported unmodified in Table 6.

### 2.7. Waiting-time alerts

The waiting_alerts function compares each queued patient's elapsed waiting time against level-specific limits of 0, 10, 30, 60, and 120 minutes for ESI levels 1 to 5, respectively, and returns the patients exceeding their limit ordered by acuity and then by the number of minutes over the limit. These limits are illustrative placeholders embedded in the code and explicitly documented as such; they are not clinically validated waiting-time standards. Selecting defensible limits requires review by clinical governance (Section 4.7).

### 2.8. Hourly arrival forecasting

For each seed, a 60-day hourly arrival series is simulated. The expected count on day d at hour h is λ(d,h) = profile(h) · dow(d mod 7), where profile(h) = 3 + 5 exp(−(h−14)²/40) + 3 exp(−(h−20)²/20) creates afternoon (around 14:00) and evening (around 20:00) peaks, and dow is a day-of-week multiplier drawn once per seed, uniform on (0.9, 1.15). Observed counts are Poisson draws with these means. The forecaster estimates a base profile as the mean hourly counts of the last 14 complete days and applies an intraday correction: the ratio of the summed observed counts over the last six hours to the summed profile values over the same hours, clipped to (0.6, 1.6), is combined as (0.5 + 0.5 · ratio) and multiplies the profile values for each forecast hour. Forecasts span horizons of one to six hours and are issued at three origins per day, 06:00, 12:00, and 18:00, so that each six-hour window lies fully within the calendar day. The first 20 days are reserved as burn-in, leaving 40 evaluation days per seed.

### 2.9. Baseline forecasting method

The benchmark is a same-hour-yesterday (seasonal-naive) baseline: for every hour in the evaluation window, the predicted count equals the observed count at the same hour on the previous day. Seasonal-naive baselines are a standard reference in demand forecasting, including ED arrivals [14], and any proposed method should demonstrate improvement over this simple reference before more elaborate models are considered.

### 2.10. Evaluation metrics

Let r denote the reference ESI level (rule-derived, Section 2.5) and ŝ the suggested level for each patient, with lower numbers indicating higher acuity. Exact agreement is the proportion of patients with ŝ = r (Equation 1). Within-one-level agreement is the proportion with | ŝ − r | <= 1 (Equation 2). Undertriage is defined, following the direction of ESI numbering, as the proportion of patients with reference level 1 or 2 who are suggested level 3, 4, or 5 (Equation 3); this is the safety-critical direction because it assigns a lower acuity than the reference to high-acuity patients. Exploratory overtriage is the symmetric proportion of patients with reference level 3 to 5 who are suggested level 1 or 2. Forecast accuracy uses the mean absolute error MAE = mean|f − a| over the six hourly points of each window, where f are forecast counts and a the realised counts, and the forecast gain is defined as 1 − MAE_model / MAE_baseline (Equation 4); a positive gain indicates the prototype outperforms the same-hour-yesterday baseline. Per-origin and per-lead-time MAE are obtained by pooling absolute errors over the corresponding windows.

(1) Exact agreement = (1/N) * SUM_i 1[s_i = r_i]  
(2) Within-one agreement = (1/N) * SUM_i 1[|s_i - r_i| <= 1]  
(3) Undertriage = SUM 1[s_i >= 3 and r_i <= 2] / SUM 1[r_i <= 2]  
(4) Forecast gain = 1 - MAE_model / MAE_baseline

### 2.11. Experimental protocol and random seeds

Three independent random seeds (0, 1, 2) define the synthetic patient cohorts of 3,000 patients each (9,000 pooled); the arrival series of seed k uses random stream k + 3 so that patient and arrival generation are statistically independent. Each seed yields 120 evaluation windows (40 days × 3 origins) and 720 hourly forecast points. Four acceptance criteria were specified before evaluation and are encoded in the repository (Table 1): within-one-level agreement >= 0.97, exact agreement >= 0.75, undertriage rate <= 0.05, and forecast gain >= 0.10. These are engineering targets intended to detect gross component defects during continuous integration; they carry no clinical meaning, and clinical performance requirements are unknown until prospective data exist. Variation across seeds reflects the stochasticity of the synthetic generator only, and must not be read as clinical uncertainty.

**Table 1. Pre-specified engineering acceptance criteria (TRL 4).**

| Criterion | Definition | Requirement | Rationale |
|---|---|---|---|
| Within-one-level agreement | Proportion of patients with suggested level within ±1 of rule-derived reference | >= 0.97 | Detect gross instability of the rule implementation under measurement noise |
| Exact agreement | Proportion with suggested level equal to rule-derived reference | >= 0.75 | Detect systematic rule divergence under noise |
| Undertriage rate | Reference ESI 1-2 suggested as ESI 3-5 | <= 0.05 | Primary safety metric; low threshold for automated testing |
| Forecast MAE gain | 1 − MAE_model / MAE_baseline versus same-hour-yesterday | >= 0.10 | Require clear improvement over the seasonal-naive reference |

*Note: these are engineering targets for component testing, not clinically validated thresholds.*

### 2.12. Reproducibility

The complete implementation, tests, documentation, and validation reports are publicly available at https://github.com/parsasohrab1/inno-medical-triage (version 0.4.0 at the time of writing). The pipeline requires Python 3.12 and NumPy. Running python -m inno_medical_triage validate reproduces every per-seed value reported in Section 3; running the unit-test suite (nine tests) verifies rule behaviour, non-empty explanations, alert ordering, forecast horizon, and reproducibility of generation. A continuous-integration workflow executes the tests and the validation suite on every push, so the acceptance status is checked automatically. All figures and tables in this article were regenerated directly from the version 0.4.0 code outputs during manuscript preparation (December 2026).

### 2.13. Ethical considerations

The study involved no human participants, animals, or real patient data; all data are synthetic and are used solely for software development and testing. Because no human subjects were involved, no ethics approval was sought, consistent with the dataset card shipped with the repository, which additionally requires de-identification, ethics approval, and a data-sharing agreement before any real data are introduced. The system's outputs are decision-support suggestions only; they do not replace clinical judgement, and the repository documentation states this restriction. Should the prototype progress to evaluation with real data, appropriate institutional review, patient safety monitoring, and governance of the suggested waiting-time limits would be required in advance.

## 3. Results

### 3.1. Triage-level agreement across seeds

Table 3 reports the four acceptance criteria for each seed together with cross-seed summary statistics, and Table 1 defines the criteria. Exact agreement was 0.9247, 0.9217, and 0.9293 for seeds 0, 1, and 2, respectively (mean 0.9252, SD 0.0039), and within-one-level agreement was 0.9957, 0.9910, and 0.9943 (mean 0.9937, SD 0.0024). All four criteria passed on all three seeds. Figure 2 shows the pooled 5 × 5 confusion matrix of suggested versus reference levels (n = 9,000). The matrix is dominated by its diagonal; 8,943 of 9,000 patients (99.37%) fell within one level of the reference, and only 57 patients (0.63%) were suggested two or more levels away: 11 reference-ESI-2 patients suggested as level 4, 37 reference-ESI-4 patients suggested as level 2, and 9 reference-ESI-5 patients suggested as level 2.

**Table 3. Triage and forecasting results by seed (3,000 synthetic patients and 120 forecast windows per seed), with acceptance criteria.**

| Metric (criterion) | Seed 0 | Seed 1 | Seed 2 | Mean (SD) | Requirement | All pass |
|---|---|---|---|---|---|---|
| Within-one-level agreement (>= 0.97) | 0.9957 | 0.9910 | 0.9943 | 0.9937 (0.0024) | >= 0.97 | Yes |
| Exact agreement (>= 0.75) | 0.9247 | 0.9217 | 0.9293 | 0.9252 (0.0039) | >= 0.75 | Yes |
| Undertriage, ref. ESI 1-2 → suggested 3-5 (<= 0.05) | 0.0139 | 0.0166 | 0.0090 | 0.0132 (0.0039) | <= 0.05 | Yes |
| Overtriage (exploratory), ref. ESI 3-5 → suggested 1-2 | 0.0339 | 0.0356 | 0.0313 | 0.0336 (0.0022) | — | — |
| Forecast MAE gain vs. same-hour-yesterday (>= 0.10) | 0.2580 | 0.2658 | 0.2515 | 0.2585 (0.0072) | >= 0.10 | Yes |
| Forecast MAE, prototype (patients/h) | 2.28 | 2.32 | 2.24 | 2.28 (0.04) | — | — |
| Forecast MAE, baseline (patients/h) | 3.07 | 3.17 | 2.99 | 3.07 (0.09) | — | — |

*SD = standard deviation across the three seeds; it reflects generator stochasticity only, not clinical uncertainty.*

![Figure](fig1_confusion.png)
*Figure 2. Confusion matrix of suggested versus rule-derived reference ESI levels, pooled over three seeds (n = 9,000). Cells show counts and row percentages; 99.37% of patients fall within one level of the reference.*

### 3.2. Mis-triage direction: undertriage and overtriage

Undertriage, the safety-critical direction, was 0.0139, 0.0166, and 0.0090 across seeds (mean 0.0132, SD 0.0039; Figure 3), below the 0.05 acceptance threshold in every seed. Pooled over seeds, every undertriage event involved a reference ESI-2 patient suggested as level 3 (51 of 3,901) or level 4 (11 of 3,901); no reference-ESI-1 patient was ever suggested level 3 to 5. Exploratory overtriage (reference ESI 3-5 suggested as ESI 1-2) was 0.0339, 0.0356, and 0.0313 (mean 0.0336, SD 0.0022); all such events were suggestions of level 2, and no reference-ESI-3-to-5 patient was suggested level 1. These rates describe robustness of the rules to simulated measurement noise on synthetic patients and are not comparable to clinical undertriage benchmarks.

**Table 4. Performance by reference ESI level, pooled across seeds (n = 9,000).**

| Reference ESI level | n | Exact agreement | Within-one agreement | Main misdirection (pooled counts) |
|---|---|---|---|---|
| ESI 1 | 810 | 0.9642 | 1.0000 | 29 patients suggested ESI 2 (overtriage within one level); never ESI 3-5 |
| ESI 2 | 3,901 | 0.9718 | 0.9972 | 51 suggested ESI 3 and 11 suggested ESI 4 (undertriage); 48 suggested ESI 1 |
| ESI 3 | 1,893 | 0.8912 | 1.0000 | 98 suggested ESI 2; 108 suggested ESI 4 |
| ESI 4 | 1,662 | 0.8381 | 0.9777 | 124 suggested ESI 3; 108 suggested ESI 5; 37 suggested ESI 2 |
| ESI 5 | 734 | 0.9196 | 0.9877 | 50 suggested ESI 4; 9 suggested ESI 2 |

*All remaining disagreement is within ±1 level; 57 of 9,000 patients (0.63%) were ≥2 levels apart.*

![Figure](fig2_triage_rates.png)
*Figure 3. Undertriage (reference ESI 1-2 suggested as ESI 3-5) and exploratory overtriage (reference ESI 3-5 suggested as ESI 1-2) by seed, against the 5% acceptance threshold for undertriage.*

### 3.3. Arrival forecasting versus baseline

The forecast MAE gain over the same-hour-yesterday baseline was 0.2580, 0.2658, and 0.2515 for seeds 0 to 2 (mean 0.2585, SD 0.0072), exceeding the 0.10 acceptance threshold in every seed (Table 3). Absolute accuracy is modest at these count levels: per seed, the prototype's overall MAE was 2.28, 2.32, and 2.24 patients per hour against baseline MAE of 3.07, 3.17, and 2.99. Figure 4a decomposes accuracy by forecast origin (pooled across seeds and days): MAE was 2.02, 2.39, and 2.42 patients per hour at origins 06:00, 12:00, and 18:00, respectively, versus 2.73, 3.25, and 3.24 for the baseline. Figure 4b shows the development across lead times: the relative gain was largest at one hour ahead (0.31) and declined to 0.23 at six hours, with non-monotonic variation at intermediate leads. All 120 windows per seed were evaluated, giving 720 hourly forecast points per seed.

**Table 5. Forecast mean absolute error (patients per hour) by forecast origin and lead time, pooled across seeds (each origin: 120 windows; each lead time: 360 hourly points).**

| Stratum | Prototype MAE | Baseline MAE | Gain |
|---|---|---|---|
| Origin 06:00 | 2.02 | 2.73 | 0.260 |
| Origin 12:00 | 2.39 | 3.25 | 0.263 |
| Origin 18:00 | 2.42 | 3.24 | 0.252 |
| Lead time 1 h | 2.15 | 3.09 | 0.306 |
| Lead time 2 h | 2.49 | 3.31 | 0.248 |
| Lead time 3 h | 2.18 | 2.84 | 0.234 |
| Lead time 4 h | 2.37 | 3.20 | 0.259 |
| Lead time 5 h | 2.28 | 3.14 | 0.273 |
| Lead time 6 h | 2.21 | 2.86 | 0.228 |

*Baseline = same hours on the previous day. Intermediate lead times vary non-monotonically; the gain declines from 1 h to 6 h overall.*

![Figure](fig3_forecast.png)
*Figure 4. Arrival-forecast accuracy versus the same-hour-yesterday baseline, pooled across seeds: (a) mean absolute error by forecast origin; (b) mean absolute error by lead time (1-6 hours ahead).*

### 3.4. Explanations produced by the rules

Table 6 lists verbatim reason strings produced by suggest_level for the first generated patient at each suggested level in the seed-0 cohort, together with the corresponding reference levels. The unit-test suite confirms that every suggestion across all seeds carries at least one reason string. In this synthetic setting the strings mirror the rule branch taken (life-saving criteria, high-risk complaint, altered consciousness, danger-zone vitals, severe pain, resource count, or the level-3 up-triage hint); whether these strings are useful to triage nurses is an open question for future clinician assessment.

**Table 6. Verbatim reason strings produced by suggest_level (seed 0; first generated patient at each suggested level).**

| Suggested level | Patient profile (observed inputs) | Reference level | Reason string(s) |
|---|---|---|---|
| 1 | 64 y, suicidal complaint, HR 154, RR 32, SBP 92, SpO₂ 85.4, GCS 6, pain 8 | 1 | immediate life-saving intervention indicated |
| 2 | 28 y, sprain, HR 102, RR 20, SBP 105, SpO₂ 96.2, GCS 13, pain 4 | 2 | altered level of consciousness |
| 3 | 2 y, fever, HR 90, RR 17, SBP 120, SpO₂ 99.6, GCS 15, pain 4, resources 2 | 3 | expected resources: 2 |
| 4 | 1 y, headache, HR 82, RR 12, SBP 122, SpO₂ 97.7, GCS 15, pain 2, resources 1 | 4 | expected resources: 1 |
| 5 | 88 y, cough, HR 86, RR 17, SBP 115, SpO₂ 98.3, GCS 15, pain 3, resources 0 | 5 | expected resources: 0 |

*Reason strings are reproduced exactly as returned by version 0.4.0; comma-separated lists occur when several criteria trigger simultaneously.*

### 3.5. Reproducibility status

Re-running python -m inno_medical_triage validate on version 0.4.0 reproduced every per-seed value in Table 3 exactly as published in the repository validation report. All nine unit tests passed, and the repository's continuous-integration workflow (tests plus validation on every push) was green at the time of manuscript preparation. The synthetic generator is deterministic under fixed seeds, and the repository states the synthetic-only scope of all reported numbers.

## 4. Discussion

### 4.1. Principal findings

This article documents a laboratory prototype that unites rule-based ESI decision support, waiting-time alerts, and short-horizon arrival forecasting in one open, reproducible module, and reports its performance against pre-specified engineering criteria. Given the circular reference labels (Section 2.5), the high within-one agreement (mean 0.9937) is best read as evidence that the rule implementation is stable under simulated measurement noise, rather than as evidence of triage accuracy. The more informative outputs are the error decomposition and the forecast comparison. Disagreements concentrate where the underlying decision is borderline by construction: exact agreement is lowest at reference ESI 4 (0.838), where the ±1 resource-estimation perturbation flips resource counts between adjacent levels, and all undertriage events arise from reference-ESI-2 patients suggested one level too low. The forecaster reduced MAE by roughly a quarter relative to a seasonal-naive baseline, with the largest advantage at one hour ahead and a decay towards six hours, a pattern consistent with the intraday correction being most informative shortly after its last observation.

### 4.2. Relation to prior work

The psychometric literature on the ESI establishes five-level triage as substantially more reliable than earlier three-level practice [4-6], and contemporary studies continue to document real-world undertriage, including in paediatric populations [8]. Against this background, our reported agreement rates cannot be compared with inter-rater reliability, because both sides of the comparison in this study come from the same rule family. In decision support, transparency and clinician-appropriate explanation are recurring determinants of adoption [9-11], and the reason strings of this prototype follow that direction while remaining far simpler than the systems surveyed in those reviews. On the forecasting side, daily-volume forecasting [12], crowding models [13], and recent hourly probabilistic approaches [14] provide a methodological ladder that a prototype such as this one should climb; the seasonal-naive baseline used here is the first rung [14]. The synthetic-data approach follows established practice in health informatics, where fully synthetic records (for example, Synthea) enable development and testing without exposing patient data [16,17].

### 4.3. Explainability of rule-based decision support

Each suggestion carries one or more reason strings that name the triggering criteria, which gives the interface three properties that clinicians value in explanations: they are case-specific, they are grounded in the system's actual decision logic, and they are auditable [11]. An audit trail also serves institutional actors: clinical governance can review which criteria fire in practice, and safety officers can trace any erroneous suggestion to a rule branch. The cost of this transparency is expressive power; a rule system cannot surface subtle interactions that a learned model might detect. The present evaluation cannot say whether the specific strings are readable or useful at the bedside, because no clinician has assessed them; that assessment is part of the TRL-5 work plan (Section 4.7).

### 4.4. Potential operational value and risks of pairing acuity support with forecasting

The design hypothesis is that pairing acuity suggestions with 1-6 hour arrival forecasts supports two coupled decisions at once: how to prioritise the patients already present, and how to prepare for the patients about to arrive. Level-specific waiting-time alerts connect the two, flagging, for instance, a queue of waiting ESI-2 patients shortly before a forecast arrival peak. This pairing is plausible but currently unevidenced; no experiment in this study measured operational outcomes, and the illustrative waiting limits embedded in the code have not been validated by clinical governance. If real-world evaluation is pursued, the forecast component must first demonstrate superiority over stronger statistical baselines on real arrival data [12-14].

### 4.5. Limitations

This study has nine limitations that bound every interpretation above. First, all data are synthetic: the generator's assumptions (latent severity, Gaussian noise, fixed complaint mix) do not represent any real ED population. Second, reference labels come from the same rule family as the suggestions, applied to noise-free inputs. Third, this circularity means the evaluation cannot measure agreement with clinical judgement; no independent clinician-labelled reference standard exists here. Fourth, generalisability is limited by construction: no comorbidities, no arrival-time acuity patterns, no missing or miscoded fields beyond the modelled noise, and no heterogeneity across hospitals. Fifth, there is no prospective, shadow-mode, or clinical validation of any kind. Sixth, three seeds provide a narrow view of generator variability; they quantify neither clinical uncertainty nor performance on unseen data. Seventh, the noise model is simplistic (independent Gaussian perturbations), whereas real measurement error and documentation error are correlated and sometimes extreme. Eighth, the forecaster is a deliberately simple profile method evaluated against a single seasonal-naive baseline, without weather, holiday, or calendar covariates. Ninth, the acceptance thresholds are engineering targets chosen for automated testing; they are not clinically derived safety requirements, and the waiting-time limits are placeholders. For these reasons, no statement in this article supports clinical use, diagnostic accuracy, or patient-outcome claims.

### 4.6. Safety considerations for clinical AI

Beyond the study's internal limits, the wider literature on clinical AI identifies risks that a future real-data evaluation must address. Algorithmic systems can encode and amplify inequity when trained or tuned on biased processes [18,19]; dataset shift can silently degrade deployed models [20]; and implementation choices, oversight, and accountability determine whether decision support helps or harms [21]. Triage is a safety-critical setting in which undertriage carries immediate harm potential [8]. Any clinical introduction of triage support should therefore treat undertriage as the primary safety metric, monitor it per subgroup and per shift, keep the clinician as the final decision-maker, and define fallback behaviour for missing or implausible inputs, which the current prototype does not yet handle.

### 4.7. Implications for future evaluation

The path from TRL 4 to clinical evidence is concrete. TRL 5 requires validation in a relevant environment: (i) an independent reference standard of ESI assignments by experienced triage nurses on real (de-identified) charts, analysed with agreement statistics such as Cohen's kappa and reported separately for undertriage; (ii) validation of the waiting-time limits by clinical governance; (iii) a prospective shadow-mode pilot in which suggestions and forecasts are recorded but not shown to staff, with safety monitoring and no influence on care; and (iv) benchmarking of the forecaster against stronger statistical baselines on real arrival series [12-14]. Only after such studies could the prototype's engineering acceptance criteria be revisited as clinically meaningful performance requirements.

## 5. Conclusions

Smart Triage is a laboratory-stage, TRL-4 software prototype that couples transparent rule-based ESI suggestions with waiting-time alerts and 1-6 hour arrival forecasts, in an open and reproducible implementation. Across three synthetic-data seeds it met all four pre-specified engineering acceptance criteria (within-one agreement mean 0.9937; exact agreement 0.9252; undertriage 0.0132; forecast MAE gain 0.2585), and every suggestion carried a human-readable reason string. These results demonstrate internal consistency of the implementation on synthetic data and nothing more: because the reference labels are rule-derived, they do not measure clinical validity, diagnostic accuracy, safety, or benefit to patients. Independent evaluation against clinician-assigned ESI levels and prospective shadow-mode testing remain future work; until those studies are done, the prototype supports, but never replaces, clinical judgement.

## Declarations

**Funding.** This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.

**Competing interests.** The author declares no competing interests. A separate declaration-of-interest statement accompanies the submission.

**Ethics approval.** Not required. The study used no human participants, animals, or real patient data; all data are synthetic. The repository dataset card requires ethics approval, de-identification, and a data-sharing agreement before any real data are introduced.

**Author contributions (CRediT).** Mohammad Parsa Sohrabi: Conceptualization, Methodology, Software, Validation, Formal analysis, Data curation, Visualization, Writing - original draft, Writing - review and editing, Project administration.

**Data availability.** No real-world data were used. Synthetic data generation is fully deterministic and included in the public code repository; the validation report is versioned in the repository (docs/validation_report.json).

**Code availability.** All code is publicly available at https://github.com/parsasohrab1/inno-medical-triage (version 0.4.0), including the unit-test suite, the validation harness (python -m inno_medical_triage validate), and a continuous-integration workflow.

## References

1. Asplin BR, Magid DJ, Rhodes KV, Solberg LI, Lurie N, Camargo CA. A conceptual model of emergency department crowding. Ann Emerg Med. 2003;42(2):173-180. doi:10.1016/S0196-0644(03)00444-X
2. Morley C, Unwin M, Peterson GM, Stankovich J, Kinsman L. Emergency department crowding: a systematic review of causes, consequences and solutions. PLoS One. 2018;13(8):e0203316. doi:10.1371/journal.pone.0203316
3. Hoot NR, Aronsky D. Systematic review of emergency department crowding: causes, effects, and solutions. Ann Emerg Med. 2008;52(2):126-136. doi:10.1016/j.annemergmed.2008.03.014
4. Wuerz RC, Milne LW, Eitel DR, Travers D, Gilboy N. Reliability and validity of a new five-level triage instrument. Acad Emerg Med. 2000;7(3):236-242. doi:10.1111/j.1553-2712.2000.tb01066.x
5. Travers DA, Waller AE, Bowling JM, Flowers D, Tintinalli J. Five-level triage system more effective than three-level in tertiary emergency department. J Emerg Nurs. 2002;28(5):395-400. doi:10.1067/men.2002.127184
6. Tanabe P, Gimbel R, Yarnold PR, Kyriacou DN, Adams JG. Reliability and validity of scores on the Emergency Severity Index version 3. Acad Emerg Med. 2004;11(1):59-65. doi:10.1197/j.aem.2003.06.013
7. Emergency Nurses Association. Emergency Severity Index Handbook. 5th ed. Schaumburg (IL): Emergency Nurses Association; 2023.
8. Sax DR, Warton EM, Kene MV, Ballard DW, Vitale TJ, Timm JA, et al. Emergency Severity Index version 4 and triage of pediatric emergency department patients. JAMA Pediatr. 2024;178(10):1027-1034. doi:10.1001/jamapediatrics.2024.2671
9. Shortliffe EH, Sepúlveda MJ. Clinical decision support in the era of artificial intelligence. JAMA. 2018;320(22):2199-2200. doi:10.1001/jama.2018.17163
10. Sutton RT, Pincock D, Baumgart DC, Sadowski DC, Fedorak RN, Kroeker KI. An overview of clinical decision support systems: benefits, risks, and strategies for success. npj Digit Med. 2020;3:17. doi:10.1038/s41746-020-0221-y
11. Tonekaboni S, Joshi S, McCradden MD, Goldenberg A. What clinicians want: contextualizing explainable machine learning for clinical end use. Proceedings of the 4th Machine Learning for Healthcare Conference. PMLR; 2019;106:359-380.
12. Jones SS, Thomas A, Evans RS, Welch SJ, Haug PJ, Snow GL. Forecasting daily patient volumes in the emergency department. Acad Emerg Med. 2008;15(2):159-170. doi:10.1111/j.1553-2712.2007.00032.x
13. Schweigler LM, Desmond JS, McCarthy ML, Bukowski KJ, Ionides EL, Younger JG. Forecasting models of emergency department crowding. Acad Emerg Med. 2009;16(4):301-308. doi:10.1111/j.1553-2712.2009.00356.x
14. Rostami-Tabar B, Browell J, Svetunkov I. Probabilistic forecasting of hourly emergency department arrivals. Health Syst. 2024;13(2):133-149. doi:10.1080/20476965.2023.2200526
15. Mankins JC. Technology readiness levels: a white paper. Washington (DC): NASA, Office of Space Access and Technology, Advanced Concepts Office; 1995.
16. Chen RJ, Lu MY, Chen TY, Williamson DFH, Mahmood F. Synthetic data in machine learning for medicine and healthcare. Nat Biomed Eng. 2021;5(6):493-497. doi:10.1038/s41551-021-00751-8
17. Walonoski J, Kramer M, Nichols J, Quina A, Moesel C, Hall D, et al. Synthea: an approach, method, and software mechanism for generating synthetic patients and the synthetic electronic health care record. J Am Med Inform Assoc. 2018;25(3):230-238. doi:10.1093/jamia/ocx079
18. Obermeyer Z, Powers B, Vogeli C, Mullainathan S. Dissecting racial bias in an algorithm used to manage the health of populations. Science. 2019;366(6464):447-453. doi:10.1126/science.aax2342
19. Seyyed-Kalantari L, Zhang H, McDermott MBA, Chen IY, Ghassemi M. Underdiagnosis bias of artificial intelligence algorithms applied to chest radiographs in under-served patient populations. Nat Med. 2021;27(12):2176-2182. doi:10.1038/s41591-021-01595-0
20. Finlayson SG, Subbaswamy A, Singh K, Broucke JG, Cottle E, Hogan H, et al. The clinician and dataset shift in artificial intelligence. N Engl J Med. 2021;385(3):283-286. doi:10.1056/NEJMc2104626
21. Char DS, Shah NH, Magnus D. Implementing machine learning in health care: addressing ethical challenges. N Engl J Med. 2018;378(11):981-983. doi:10.1056/NEJMp1714229
22. Liu X, Faes L, Kale AU, Wagner SK, Fu DJ, Bruynseels A, et al. A comparison of deep learning performance against health-care professionals in detecting diseases from medical imaging: a systematic review and meta-analysis. Lancet Digit Health. 2019;1(6):e271-e297. doi:10.1016/S2589-7500(19)30123-2