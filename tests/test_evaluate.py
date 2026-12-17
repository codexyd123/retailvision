"""Run from the project root with python -B -m unittest discover -s tests."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from evaluate import compare, evaluate_manifest, load_events

ROOT = Path(__file__).resolve().parents[1]


class EventMatchingTests(unittest.TestCase):
    def test_reference_log_matches_development_labels(self):
        report = compare(load_events(ROOT / "demo_labels.csv"),
                         load_events(ROOT / "docs/media/events.csv"))
        self.assertEqual((report["IN"]["matched"], report["OUT"]["matched"]), (9, 5))
        self.assertEqual(report["event_f1"], 1.0)

    def test_unsorted_times_boundaries_and_duplicates(self):
        labels = {"IN": [4, 1, 2], "OUT": [3]}
        predictions = {"IN": [2.5, 1.5, 2.5], "OUT": [2.5]}
        report = compare(labels, predictions)
        self.assertEqual(report["IN"]["missed_s"], [4])
        self.assertEqual(report["IN"]["extra_s"], [2.5])
        self.assertEqual(report["OUT"]["matched"], 1)
        self.assertEqual(report["event_f1"], .75)

    def test_wrong_direction_is_a_miss_and_an_extra(self):
        report = compare({"IN": [3], "OUT": []}, {"IN": [], "OUT": [3]})
        self.assertEqual(report["IN"]["missed_s"], [3])
        self.assertEqual(report["OUT"]["extra_s"], [3])
        self.assertEqual(report["event_f1"], 0)

    def test_tolerance_is_inclusive_even_for_decimal_seconds(self):
        labels = {"IN": [1], "OUT": [1.1]}
        predictions = {"IN": [1.1], "OUT": [1]}
        self.assertEqual(compare(labels, predictions, .1)["event_f1"], 1)
        self.assertEqual(compare(labels, predictions, .099)["event_f1"], 0)

    def test_empty_clips_and_invalid_tolerance(self):
        empty = {"IN": [], "OUT": []}
        report = compare(empty, empty)
        for metric in ("precision", "recall", "event_f1"):
            self.assertIsNone(report[metric])
        for value in (-1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                compare(empty, empty, value)


class ManifestTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=ROOT / "tests")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.manifest = self.folder / "clips.csv"
        self.empty = self.folder / "empty.csv"
        self.empty.write_text("time_s,direction\n", encoding="utf-8")
        self.one = self.folder / "one.csv"
        self.one.write_text("time_s,direction,track_id\n1,in,8\n", encoding="utf-8-sig")

    def write_manifest(self, rows):
        self.manifest.write_text("clip,labels,predictions\n" + rows, encoding="utf-8-sig")

    def test_same_time_in_different_clips_never_matches(self):
        self.write_manifest("A,one.csv,empty.csv\nB,empty.csv,one.csv\n")
        report = evaluate_manifest(self.manifest)
        overall = report["overall"]
        self.assertEqual(overall["matched"], 0)
        self.assertEqual((overall["missed"], overall["extra"]), (1, 1))
        self.assertEqual(overall["sum_abs_count_error"], 2)
        self.assertEqual(overall["count_wape"], 2.0)
        self.assertIsNone(report["by_direction"]["OUT"]["count_wape"])
        self.assertEqual(report["clips"]["A"]["IN"]["missed_s"], [1])
        self.assertEqual(report["clips"]["B"]["IN"]["extra_s"], [1])

    def test_micro_average_weights_events_and_separates_directions(self):
        (self.folder / "busy.csv").write_text("time_s,direction\n1,IN\n2,IN\n3,OUT\n")
        (self.folder / "exit.csv").write_text("time_s,direction\n1,OUT\n")
        self.write_manifest("busy,busy.csv,busy.csv\nquiet,one.csv,exit.csv\n")
        report = evaluate_manifest(self.manifest)
        self.assertEqual(report["overall"]["event_f1"], .75)
        self.assertEqual(report["overall"]["count_wape"], .5)
        self.assertEqual(report["by_direction"]["IN"]["recall"], .66667)
        self.assertEqual(report["by_direction"]["OUT"]["precision"], .5)

    def test_empty_references_do_not_hide_false_positives(self):
        self.write_manifest("A,empty.csv,one.csv\n")
        overall = evaluate_manifest(self.manifest)["overall"]
        self.assertEqual(overall["event_f1"], 0)
        self.assertEqual(overall["sum_abs_count_error"], 1)
        self.assertIsNone(overall["count_wape"])

    def test_invalid_manifest_and_event_files(self):
        for rows in ("", "a,one.csv,\n", "a,one.csv,empty.csv\na,empty.csv,one.csv\n"):
            self.write_manifest(rows)
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                evaluate_manifest(self.manifest)
        for data in ("x,t\n", "time_s,direction\n0,UNKNOWN", "time_s,direction\nNaN,IN",
                     "time_s,direction\n-1,OUT", "time_s,direction\ninvalid,IN"):
            self.one.write_text(data)
            with self.subTest(data=data), self.assertRaises(ValueError):
                load_events(self.one)

    def test_cli_preserves_single_file_mode_and_adds_manifest(self):
        command = [sys.executable, "-B", str(ROOT / "evaluate.py")]
        self.write_manifest("A,one.csv,one.csv\n")
        single = subprocess.check_output(command + [self.one, self.one, "--tolerance", "0"])
        batch = subprocess.check_output(command + ["--manifest", self.manifest, "--tolerance", "0"])
        self.assertEqual(json.loads(single), json.loads(batch)["clips"]["A"])
        conflict = subprocess.run(command + [self.one, self.one, "--manifest", self.manifest],
                                  capture_output=True)
        self.assertEqual(conflict.returncode, 2)


if __name__ == "__main__":
    unittest.main()
