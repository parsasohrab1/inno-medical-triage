"""Download and normalise public NHAMCS emergency-department visit microdata."""
from __future__ import annotations

import zipfile
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd

NHAMCS_STATA_BASE = "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/dataset_documentation/nhamcs/stata/"
NHAMCS_YEAR_ZIP = {2019: "ED2019-stata.zip", 2021: "ed2021-stata.zip"}
MIMIC_ED_DEMO_ZIP = "https://physionet.org/static/published-projects/mimic-iv-ed-demo/mimic-iv-ed-demo-2.2.zip"

# RFV13D broader-category ranges → complaint token for suggest_level (subset; else abdominal_pain default).
COMPLAINT_FROM_RFV = [
    ("chest_pain", [(1050, 1050), (1260, 1274)]),
    ("stroke_signs", [(1200, 1229)]),
    ("cough", [(1400, 1499)]),
    ("abdominal_pain", [(1500, 1639)]),
    ("headache", [(1200, 1209)]),
    ("fever", [(1005, 1012), (2001, 2099)]),
    ("severe_bleeding", [(5001, 5799)]),
    ("back_pain", [(1900, 1999)]),
]


def _complaint_from_rfv(code: float) -> str:
    if not np.isfinite(code):
        return "abdominal_pain"
    c = int(code)
    for name, ranges in COMPLAINT_FROM_RFV:
        for lo, hi in ranges:
            if lo <= c <= hi:
                return name
    return "abdominal_pain"


def download_nhamcs(year: int, cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    name = NHAMCS_YEAR_ZIP[year]
    zpath = cache_dir / name
    if not zpath.is_file():
        urlretrieve(NHAMCS_STATA_BASE + name, zpath)
    edir = cache_dir / f"ed{year}"
    if not list(edir.rglob("*.dta")):
        edir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zpath) as zf:
            for n in zf.namelist():
                if n.lower().endswith(".dta"):
                    zf.extract(n, edir)
    return sorted(edir.rglob("*.dta"))[0]


def load_nhamcs_visits(years: tuple[int, ...] = (2019, 2021), cache_dir: Path | None = None) -> pd.DataFrame:
    cache_dir = cache_dir or Path("data/public/nhamcs")
    frames = []
    for y in years:
        dta = download_nhamcs(y, cache_dir)
        df = pd.read_stata(dta, convert_categoricals=False)
        df.columns = [c.upper() for c in df.columns]
        df["YEAR_"] = y
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    return prep_nhamcs(raw)


def prep_nhamcs(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["acuity_ref"] = pd.to_numeric(df["IMMEDR"], errors="coerce")
    df = df[df["acuity_ref"].between(1, 5)].copy()
    df["age"] = pd.to_numeric(df["AGE"], errors="coerce").clip(0, 120)
    df["hr"] = pd.to_numeric(df.get("PULSE"), errors="coerce")
    df["rr"] = pd.to_numeric(df.get("RESPR"), errors="coerce")
    df["sbp"] = pd.to_numeric(df.get("BPSYS"), errors="coerce")
    df["spo2"] = 98.0  # NHAMCS ED public-use file has no SpO₂; documented imputation
    df["gcs"] = 15
    df["pain"] = 5
    df["complaint"] = df["RFV13D"].map(_complaint_from_rfv)
    res = (
        (df.get("ANYIMAGE", 0) == 1).astype(int)
        + (df.get("CATSCAN", 0) == 1).astype(int)
        + (df.get("MRI", 0) == 1).astype(int)
        + (df.get("CBC", 0) == 1).astype(int)
        + (df.get("CMP", 0) == 1).astype(int)
    ).clip(0, 3)
    df["expected_resources"] = res
    df["needs_lifesaving"] = (df["acuity_ref"] == 1) | (df.get("DOA", 0) == 1)
    df["hour"] = pd.to_numeric(df["ARRTIME"], errors="coerce")
    df.loc[df["hour"] < 0, "hour"] = np.nan
    df["hour"] = (df["hour"] // 100).clip(0, 23)
    df["patwt"] = pd.to_numeric(df["PATWT"], errors="coerce").fillna(1.0)
    df["has_vitals"] = df[["hr", "rr", "sbp"]].notna().all(axis=1)
    return df


def patient_row(r: pd.Series) -> dict:
    return dict(
        age=int(r["age"]),
        hr=float(r["hr"] if np.isfinite(r["hr"]) else 90),
        rr=float(r["rr"] if np.isfinite(r["rr"]) else 18),
        sbp=float(r["sbp"] if np.isfinite(r["sbp"]) else 120),
        spo2=float(r["spo2"]),
        gcs=int(r["gcs"]),
        pain=int(r["pain"]),
        complaint=str(r["complaint"]),
        needs_lifesaving=bool(r["needs_lifesaving"]),
        expected_resources=int(r["expected_resources"]),
    )


def hourly_arrival_matrix(df: pd.DataFrame) -> np.ndarray:
    """Return (days, 24) unweighted visit counts by calendar order within pooled years."""
    sub = df[df["hour"].notna()].copy()
    sub["day_id"] = sub.groupby(["YEAR_", "VMONTH", "VDAYR"]).ngroup()
    days = sorted(sub["day_id"].unique())
    y = np.zeros((len(days), 24))
    for i, d in enumerate(days):
        g = sub[sub["day_id"] == d]
        for h in range(24):
            y[i, h] = (g["hour"] == h).sum()
    return y


def download_mimic_ed_demo(cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    zpath = cache_dir / "mimic-iv-ed-demo-2.2.zip"
    if not zpath.is_file():
        urlretrieve(MIMIC_ED_DEMO_ZIP, zpath)
    root = cache_dir / "mimic-ed-demo"
    if not list(root.rglob("triage.csv.gz")):
        with zipfile.ZipFile(zpath) as zf:
            zf.extractall(root)
    return root


def load_mimic_ed_demo_triage(cache_dir: Path | None = None) -> pd.DataFrame:
    import gzip

    cache_dir = cache_dir or Path("data/public/mimic-ed-demo")
    root = download_mimic_ed_demo(cache_dir)
    triage_path = next(root.rglob("triage.csv.gz"))
    with gzip.open(triage_path, "rt", encoding="utf-8") as f:
        tri = pd.read_csv(f)
    tri["acuity_ref"] = pd.to_numeric(tri["acuity"], errors="coerce")
    tri = tri[tri["acuity_ref"].between(1, 5)].copy()

    def row_to_patient(r):
        chief = (str(r.get("chiefcomplaint") or "unknown")).lower()
        if "chest" in chief:
            comp = "chest_pain"
        elif "head" in chief:
            comp = "headache"
        elif "abdom" in chief:
            comp = "abdominal_pain"
        else:
            comp = "abdominal_pain"
        pain = r.get("pain")
        try:
            pain = int(float(pain)) if pd.notna(pain) else 5
        except (TypeError, ValueError):
            pain = 5
        pain = int(np.clip(pain, 0, 10))
        return dict(
            age=40,
            hr=float(r["heartrate"]) if pd.notna(r.get("heartrate")) else 90.0,
            rr=float(r["resprate"]) if pd.notna(r.get("resprate")) else 18.0,
            sbp=float(r["sbp"]) if pd.notna(r.get("sbp")) else 120.0,
            spo2=float(r["o2sat"]) if pd.notna(r.get("o2sat")) else 98.0,
            gcs=15,
            pain=pain,
            complaint=comp,
            needs_lifesaving=False,
            expected_resources=2,
        )

    tri["patient"] = tri.apply(row_to_patient, axis=1)
    tri["acuity_ref"] = tri["acuity_ref"].astype(int)
    return tri