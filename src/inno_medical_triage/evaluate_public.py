"""Reproducible maturity-level-5 evaluation on public NHAMCS (+ MIMIC-IV-ED demo hold-out)."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.linear_model import LogisticRegression

from . import core
from .public_data import (
    load_mimic_ed_demo_triage,
    load_nhamcs_visits,
    hourly_arrival_matrix,
    patient_row,
)


def _weighted_metrics(ref: np.ndarray, pred: np.ndarray, w: np.ndarray) -> dict:
    w = np.asarray(w, float)
    w = w / w.sum()
    within = np.sum(w * (np.abs(pred - ref) <= 1))
    exact = np.sum(w * (pred == ref))
    hi = ref <= 2
    if hi.any():
        undertriage = np.sum(w[hi] * (pred[hi] >= 3)) / w[hi].sum()
    else:
        undertriage = float("nan")
    return {
        "within_one_level": float(within),
        "exact_agreement": float(exact),
        "undertriage_rate": float(undertriage),
        "n": int(len(ref)),
    }


def _majority_baseline(train_ref: np.ndarray, train_w: np.ndarray, test_ref: np.ndarray) -> np.ndarray:
    w = np.asarray(train_w, float)
    counts = {}
    for r, wi in zip(train_ref, w):
        counts[int(r)] = counts.get(int(r), 0.0) + wi
    mode = max(counts, key=counts.get)
    return np.full(len(test_ref), mode, dtype=int)


def _vitals_threshold_baseline(patients: list[dict]) -> np.ndarray:
    out = []
    for p in patients:
        if p["sbp"] < 90 or p["hr"] > 120 or p["rr"] > 24:
            out.append(2)
        elif p["expected_resources"] >= 2:
            out.append(3)
        else:
            out.append(4)
    return np.array(out, dtype=int)


def _logistic_baseline(
    train_x: np.ndarray, train_y: np.ndarray, train_w: np.ndarray, test_x: np.ndarray
) -> np.ndarray:
    clf = LogisticRegression(max_iter=2000)
    clf.fit(train_x, train_y, sample_weight=train_w)
    return clf.predict(test_x).astype(int)


def _features(patients: list[dict]) -> np.ndarray:
    return np.array(
        [[p["age"], p["hr"], p["rr"], p["sbp"], p["pain"], p["expected_resources"]] for p in patients],
        dtype=float,
    )


def forecast_block(y: np.ndarray) -> dict:
    em, eb = [], []
    for d in range(14, y.shape[0]):
        for hr in (8, 12, 16):
            if hr + 6 > 24:
                continue
            f = core.forecast_arrivals(y[: d + 1], hr)
            actual = y[d, hr : hr + 6]
            em.append(np.abs(f - actual).mean())
            eb.append(np.abs(y[d - 1, hr : hr + 6] - actual).mean())
    em, eb = np.array(em), np.array(eb)
    gain = float(1.0 - em.mean() / eb.mean()) if eb.mean() > 0 else float("nan")
    return {
        "arrival_forecast_mae_model": float(em.mean()),
        "arrival_forecast_mae_baseline": float(eb.mean()),
        "arrival_forecast_gain": gain,
        "n_forecast_slices": int(len(em)),
    }


def bootstrap_ci(
    ref: np.ndarray, pred: np.ndarray, w: np.ndarray, n_boot: int = 400, seed: int = 0
) -> dict:
    rng = np.random.default_rng(seed)
    n = len(ref)
    stats = {"within_one_level": [], "undertriage_rate": []}
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        m = _weighted_metrics(ref[idx], pred[idx], w[idx])
        stats["within_one_level"].append(m["within_one_level"])
        stats["undertriage_rate"].append(m["undertriage_rate"])
    out = {}
    for k, vals in stats.items():
        lo, hi = np.percentile(vals, [2.5, 97.5])
        out[k] = {"point": float(np.mean(vals)), "ci95_low": float(lo), "ci95_high": float(hi)}
    return out


def _plot_confusion(ref, pred, w, path: Path, title: str):
    levels = [1, 2, 3, 4, 5]
    mat = np.zeros((5, 5))
    w = np.asarray(w, float)
    for r, p, wi in zip(ref, pred, w):
        mat[int(r) - 1, int(p) - 1] += wi
    mat = mat / mat.sum()
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(mat, cmap="Blues", vmin=0, vmax=mat.max())
    ax.set_xticks(range(5), levels)
    ax.set_yticks(range(5), levels)
    ax.set_xlabel("Suggested level")
    ax.set_ylabel("NHAMCS immediacy (1–5)")
    ax.set_title(title)
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _plot_baselines(rows: list[dict], path: Path):
    names = [r["model"] for r in rows]
    within = [r["within_one_level"] for r in rows]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.barh(names, within, color="#2c6e9b")
    ax.set_xlim(0, 1)
    ax.set_xlabel("Weighted within-one-level agreement")
    ax.set_title("NHAMCS 2019+2021 test fold (20% chronological)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _plot_forecast(fc: dict, path: Path):
    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.bar(
        ["Same-hour-yesterday", "Smart-Triage forecast"],
        [fc["arrival_forecast_mae_baseline"], fc["arrival_forecast_mae_model"]],
        color=["#888", "#2c6e9b"],
    )
    ax.set_ylabel("Mean absolute error (visits/hour)")
    ax.set_title("NHAMCS hourly arrival forecast (6-hour horizon)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def run(out_dir: Path | None = None, figures_dir: Path | None = None) -> dict:
    out_dir = out_dir or Path(".")
    figures_dir = figures_dir or out_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    df = load_nhamcs_visits()
    df = df[df["has_vitals"]].copy()
    df = df.sort_values(["YEAR_", "VMONTH", "VDAYR"]).reset_index(drop=True)
    n = len(df)
    split = int(n * 0.8)
    train, test = df.iloc[:split], df.iloc[split:]

    def pack(frame):
        patients = [patient_row(r) for _, r in frame.iterrows()]
        ref = frame["acuity_ref"].astype(int).to_numpy()
        w = frame["patwt"].to_numpy()
        return patients, ref, w

    tr_p, tr_ref, tr_w = pack(train)
    te_p, te_ref, te_w = pack(test)

    smart = np.array([core.suggest_level(p)[0] for p in te_p], dtype=int)
    maj = _majority_baseline(tr_ref, tr_w, te_ref)
    vit = _vitals_threshold_baseline(te_p)
    logi = _logistic_baseline(_features(tr_p), tr_ref, tr_w, _features(te_p))

    rows = []
    for name, pred in [
        ("Smart-Triage rules", smart),
        ("Majority acuity (train)", maj),
        ("Vitals threshold heuristic", vit),
        ("Logistic regression (vitals)", logi),
    ]:
        m = _weighted_metrics(te_ref, pred, te_w)
        m["model"] = name
        rows.append(m)

    y = hourly_arrival_matrix(df)
    fc = forecast_block(y)
    ci = bootstrap_ci(te_ref, smart, te_w)

    mimic = load_mimic_ed_demo_triage()
    mim_pat = mimic["patient"].tolist()
    mim_ref = mimic["acuity_ref"].astype(int).to_numpy()
    mim_pred = np.array([core.suggest_level(p)[0] for p in mim_pat], dtype=int)
    mim_m = _weighted_metrics(mim_ref, mim_pred, np.ones(len(mim_ref)))

    rep = {
        "package": "inno_medical_triage",
        "maturity_level": 5,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data": {
            "primary": {
                "name": "CDC/NCHS NHAMCS Emergency Department public-use files",
                "years": [2019, 2021],
                "url": "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/dataset_documentation/nhamcs/stata/",
                "licence": "U.S. Government public use (NHAMCS)",
                "reference_label": "IMMEDR immediacy rating 1–5 (proxy for ESI-style acuity; not nurse ESI)",
                "weight": "PATWT visit weight",
                "limits": "No SpO₂ or GCS in NHAMCS ED file; SpO₂ imputed 98, GCS 15, pain 5; chief complaint mapped from RFV13D.",
            },
            "secondary": {
                "name": "MIMIC-IV-ED demo 2.2 (PhysioNet)",
                "url": "https://physionet.org/content/mimic-iv-ed-demo/2.2/",
                "licence": "PhysioNet Credentialed Health Data License 1.5.0 (demo subset)",
                "reference_label": "ED nurse triage acuity field (1–5)",
                "n_visits": int(len(mimic)),
            },
        },
        "split": {"method": "chronological 80/20 on pooled visits with complete vitals", "train_n": int(len(train)), "test_n": int(len(test))},
        "nhamcs_test_baselines": rows,
        "nhamcs_test_smart_triage": rows[0],
        "nhamcs_test_bootstrap_ci": ci,
        "arrival_forecast": fc,
        "mimic_ed_demo": mim_m,
        "reproduce": "PYTHONPATH=src python -m inno_medical_triage pipeline",
    }

    _plot_confusion(te_ref, smart, te_w, figures_dir / "fig_confusion_nhamcs.png", "Smart-Triage vs NHAMCS immediacy")
    _plot_baselines(rows, figures_dir / "fig_baseline_within_one.png")
    _plot_forecast(fc, figures_dir / "fig_arrival_forecast.png")

    out_path = out_dir / "results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2)
    return rep