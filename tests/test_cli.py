"""End-to-end tests for the command line and exported data contract."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd


class CommandLineExports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory(prefix="sugar_trajectory_cli_")
        cls.root = Path(cls.workspace.name)
        cls.demo = cls.root / "demo"
        completed = cls.run_command("demo", "--seed", "42", "--no-plot", "--out", str(cls.demo))
        if completed.returncode != 0:
            raise AssertionError(completed.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.workspace.cleanup()

    @classmethod
    def run_command(cls, *arguments):
        # Invoked from a separate working directory to exercise installation or
        # the caller's PYTHONPATH, rather than importing from the repo cwd.
        return subprocess.run(
            [sys.executable, "-m", "sugar_trajectory", *arguments],
            cwd=cls.root, capture_output=True, text=True, timeout=60,
        )

    def read_strict_json(self, path):
        def invalid_constant(token):
            raise AssertionError(f"Non-JSON numeric token: {token}")
        return json.loads(path.read_text(encoding="utf-8"), parse_constant=invalid_constant)

    def test_demo_is_repeatable_and_retains_unresolved_rows(self):
        second = self.root / "repeat_demo"
        command = self.run_command("demo", "--seed", "42", "--no-plot", "--out", str(second))
        self.assertEqual(command.returncode, 0, command.stderr)
        for name in ["synthetic_data.csv", "transition_summary.csv", "fit_diagnostics.csv"]:
            self.assertEqual((self.demo / name).read_bytes(), (second / name).read_bytes(), name)
        data = pd.read_csv(self.demo / "synthetic_data.csv")
        self.assertEqual(data.shape, (330, 7))
        self.assertTrue(data["Season"].str.startswith("Toy").all())
        self.assertEqual(data.groupby(["Season", "DAFB"]).size().unique().tolist(), [5])
        summary = pd.read_csv(self.demo / "transition_summary.csv")
        self.assertEqual(len(summary), 6 * 2 * 2 * 2)
        self.assertEqual(summary.groupby(["Season", "method"]).size().unique().tolist(), [4])
        unresolved = summary.loc[~summary["resolved"]]
        self.assertGreater(len(unresolved), 0)
        self.assertTrue(unresolved[["onset", "peak", "centroid", "end"]].isna().all().all())
        self.assertEqual(set(summary.loc[summary.method == "natural", "fit_form"]), {"natural_cubic_smoothing_spline_edf4"})
        self.assertTrue(set(summary.loc[summary.method == "fitpack", "fit_form"]) <= {"global_cubic", "adaptive_cubic_spline"})
        manifest = self.read_strict_json(self.demo / "run_manifest.json")
        self.assertEqual(manifest["data_origin"], "fully synthetic")
        self.assertFalse(manifest["full_manuscript_reproduction_claimed"])
        self.assertEqual(manifest["purpose"], "synthetic demonstration")
        self.assertEqual(manifest["seed"], 42)
        for name, record in manifest["files"].items():
            content = (self.demo / name).read_bytes()
            self.assertEqual(record["bytes"], len(content))
            self.assertEqual(record["sha256"], hashlib.sha256(content).hexdigest())
        self.assertFalse(list(self.demo.glob("*.png")))
        self.assertFalse(list(self.demo.glob("*.pdf")))

    def test_analyze_roundtrip_and_column_mapping_preserve_summaries(self):
        original = pd.read_csv(self.demo / "transition_summary.csv")
        input_data = self.demo / "synthetic_data.csv"
        mapped_data = self.root / "mapped.csv"
        names = {"Season": "Year", "Replicate": "Tree_ID", "DAFB": "day",
                 "Fructose": "A", "Glucose": "B", "Sorbitol": "C", "Sucrose": "D"}
        pd.read_csv(input_data).rename(columns=names).to_csv(mapped_data, index=False)
        cases = [
            (input_data, self.root / "roundtrip", []),
            (mapped_data, self.root / "mapped_output", [
                "--group-col", "Year", "--replicate-col", "Tree_ID", "--time-col", "day",
                "--components", "A", "B", "C", "D",
            ]),
        ]
        for path, output, options in cases:
            with self.subTest(input=path.name):
                command = self.run_command("analyze", str(path), "--out", str(output), "--no-plot", *options)
                self.assertEqual(command.returncode, 0, command.stderr)
                actual = pd.read_csv(output / "transition_summary.csv")
                pd.testing.assert_frame_equal(actual, original, check_exact=False, atol=2e-7, rtol=2e-7)
                manifest = self.read_strict_json(output / "run_manifest.json")
                self.assertEqual(manifest["data_origin"], "user supplied")
                self.assertEqual(manifest["input_basename"], path.name)
                self.assertEqual(manifest["input_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
                self.assertNotIn(str(path.resolve()), (output / "run_manifest.json").read_text())
                self.assertFalse((output / "synthetic_data.csv").exists())

    def test_duplicate_input_exits_two_without_false_success(self):
        data = pd.read_csv(self.demo / "synthetic_data.csv")
        duplicated = self.root / "duplicate.csv"
        pd.concat([data, data.iloc[[0]]], ignore_index=True).to_csv(duplicated, index=False)
        output = self.root / "invalid_output"
        command = self.run_command("analyze", str(duplicated), "--out", str(output), "--no-plot")
        self.assertEqual(command.returncode, 2)
        self.assertIn("duplicate", command.stderr.lower())
        self.assertNotIn("Saved results", command.stdout)
        self.assertFalse((output / "run_manifest.json").exists())

    def test_module_entry_point_and_csv_numeric_values(self):
        version = self.run_command("--version")
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertRegex(version.stdout.strip(), r"^\d+\.\d+\.\d+")
        for path in self.demo.glob("*.csv"):
            frame = pd.read_csv(path)
            numbers = frame.select_dtypes(include=[np.number]).to_numpy(dtype=float)
            self.assertFalse(np.isinf(numbers).any(), path.name)
        self.read_strict_json(self.demo / "run_manifest.json")


if __name__ == "__main__":
    unittest.main()
