# Maturity level 5 — inno-medical-triage

Maturity level 5 here means a reproducible, one-command evaluation pipeline on real public emergency-department data with baselines, bootstrap uncertainty, and artefact outputs (`results.json`, figures)—not deployed clinical use.

| Capability | Evidence |
|---|---|
| Public data ingest | `public_data.py` downloads NHAMCS Stata zips and MIMIC-IV-ED demo |
| Reproducible run | `python -m inno_medical_triage pipeline` |
| Baselines | Majority acuity, vitals heuristic, logistic regression |
| Honest limits | Missing SpO₂/GCS documented in `PUBLIC_DATA.md` |
| CI | Unit tests + optional synthetic `validate` (lab only) |

Synthetic `validate` targets internal regression only; do not cite its metrics in manuscripts.