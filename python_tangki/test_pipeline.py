#!/usr/bin/env python3
"""Uji regresi pipeline pengolahan tangki; seluruh data yang dibuat di sini sintetis."""
from __future__ import annotations

import argparse
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import buat_csv_uji as generator  # noqa: E402
import pengolahan as pipeline  # noqa: E402


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.params = dict(pipeline.PARAMETER_DEFAULT)
        self.params.update({"ada_bocor": True, "t_bocor_s": 60.0, "a_cm2": math.pi * 0.30 ** 2 / 4.0,
                            "a_bocor_cm2": math.pi * 0.80 ** 2 / 4.0})

    def test_piecewise_matches_generator(self):
        t = np.arange(0.0, 121.0, 5.0)
        analytical = pipeline.h_teori_piecewise(20.0, t, 0.0, 0.60, self.params)
        generated = np.array([generator.tinggi_model(x) for x in t])
        self.assertTrue(np.allclose(analytical, generated, atol=1e-10))

    def test_rk4_converges(self):
        t = np.arange(0.0, 121.0, 5.0)
        result = pipeline.konvergensi(20.0, t, 0.0, 0.60, self.params)
        errors = [row["galat_maks_cm"] for row in result["langkah"]]
        self.assertLess(errors[-1], 1e-4)
        self.assertLessEqual(errors[-1], errors[0])

    def test_metadata_and_per_file_diameter(self):
        with tempfile.TemporaryDirectory() as tmp:
            path_a = Path(tmp) / "d030.csv"
            path_b = Path(tmp) / "d050.csv"
            generator.tulis_csv(path_a, derau=0.0, d_lubang=0.30, seed=1)
            generator.tulis_csv(path_b, derau=0.0, d_lubang=0.50, seed=2)
            _, params_a, synthetic_a = pipeline.baca_csv(str(path_a), {})
            _, params_b, synthetic_b = pipeline.baca_csv(str(path_b), {})
            self.assertTrue(synthetic_a and synthetic_b)
            self.assertNotEqual(params_a["d_lubang_cm"], params_b["d_lubang_cm"])
            self.assertAlmostEqual(params_a["a_cm2"], math.pi * 0.30 ** 2 / 4.0)
            self.assertAlmostEqual(params_b["a_cm2"], math.pi * 0.50 ** 2 / 4.0)

    def test_five_replicates_produce_between_run_uncertainty(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            out_dir = Path(tmp) / "out"
            data_dir.mkdir()
            args = argparse.Namespace(jendela=3, frac_latih=0.6, langkah_maks=0.1,
                                      t_min=None, t_max=None)
            rows = []
            for seed in range(1, 6):
                path = data_dir / f"ulang_{seed}.csv"
                generator.tulis_csv(path, derau=0.02, seed=seed)
                rows.append(pipeline.proses(str(path), args, {}, str(out_dir)))
            grouped = pipeline.gabungkan(rows)
            self.assertEqual(len(grouped), 1)
            summary = next(iter(grouped.values()))
            self.assertEqual(summary["n_ulangan"], 5)
            self.assertTrue(np.isfinite(summary["uA_antarulangan"]))
            self.assertTrue(np.isfinite(summary["uc_baku"]))

    def test_persistent_alarm_is_monotonic(self):
        events = [0, 0, 1, 1, 0, 0, 0]
        status = []
        count = 0
        latched = False
        for event in events:
            count = count + 1 if event else 0
            if count >= 2:
                latched = True
            status.append(int(latched))
        self.assertEqual(status, [0, 0, 0, 1, 1, 1, 1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
