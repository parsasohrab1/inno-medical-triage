# Public data card — Smart Triage evaluation

## Primary: NHAMCS Emergency Department (2019, 2021)

| Field | Value |
|---|---|
| Source | U.S. CDC/NCHS National Hospital Ambulatory Medical Care Survey, ED public-use files |
| URL | https://ftp.cdc.gov/pub/Health_Statistics/NCHS/dataset_documentation/nhamcs/stata/ |
| Licence | U.S. Government public-use microdata (visit weights `PATWT`) |
| Reference label | `IMMEDR` immediacy 1–5 (aligned with ESI-like levels; not the same instrument as nurse-recorded ESI) |
| Accessed | 2026-12-21 |

**Visit features used:** age, pulse, respiration, systolic BP, RFV13D→complaint group, imaging/lab flags→expected resources proxy.

**Imputations (documented):** SpO₂ fixed at 98 (field absent), GCS 15, pain 5 when not collected.

## Secondary: MIMIC-IV-ED demo 2.2

| Field | Value |
|---|---|
| URL | https://physionet.org/content/mimic-iv-ed-demo/2.2/ |
| Licence | PhysioNet Credentialed Health Data License 1.5.0 (demo subset only) |
| Label | Nurse triage `acuity` 1–5 |
| Role | Small external sanity check; not powered for generalisation |

## Not used
- Synthetic generator metrics for publication claims
- UCI acute inflammation (reserved for DiagTriage sibling study)