import json
import unittest
from pathlib import Path
from unittest import mock

from inno_medical_triage.evaluate_public import _weighted_metrics
import numpy as np


class TestPublicMetrics(unittest.TestCase):
    def test_weighted_within_one(self):
        ref = np.array([1, 2, 3, 3])
        pred = np.array([1, 3, 3, 5])
        w = np.ones(4)
        m = _weighted_metrics(ref, pred, w)
        self.assertAlmostEqual(m["within_one_level"], 0.75)
        self.assertAlmostEqual(m["undertriage_rate"], 0.5)  # ref 2 → pred 3

    @mock.patch("inno_medical_triage.evaluate_public.load_nhamcs_visits")
    @mock.patch("inno_medical_triage.evaluate_public.load_mimic_ed_demo_triage")
    def test_run_writes_results(self, mim_mock, nhamcs_mock):
        import pandas as pd
        from inno_medical_triage import public_data

        rows = []
        for i, ac in enumerate([1, 2, 3, 3, 4, 5] * 20):
            rows.append(
                {
                    "IMMEDR": ac,
                    "AGE": 40,
                    "PULSE": 80 + i % 10,
                    "RESPR": 18,
                    "BPSYS": 120,
                    "RFV13D": 1545,
                    "ANYIMAGE": 0,
                    "CATSCAN": 0,
                    "MRI": 0,
                    "CBC": 0,
                    "CMP": 0,
                    "ARRTIME": 1400,
                    "PATWT": 1.0,
                    "YEAR_": 2019,
                    "VMONTH": 1,
                    "VDAYR": 1 + (i % 28),
                    "DOA": 0,
                }
            )
        nhamcs_mock.return_value = public_data.prep_nhamcs(pd.DataFrame(rows))
        mim_mock.return_value = pd.DataFrame(
            {"acuity_ref": [2, 3], "patient": [public_data.patient_row(nhamcs_mock.return_value.iloc[0])] * 2}
        )
        tmp = Path("/tmp/smart-triage-test-out")
        tmp.mkdir(exist_ok=True)
        from inno_medical_triage.evaluate_public import run

        rep = run(out_dir=tmp, figures_dir=tmp / "figures")
        self.assertEqual(rep["maturity_level"], 5)
        self.assertTrue((tmp / "results.json").is_file())
        with open(tmp / "results.json", encoding="utf-8") as f:
            json.load(f)


if __name__ == "__main__":
    unittest.main()