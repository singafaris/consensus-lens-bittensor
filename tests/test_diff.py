import json
import subprocess
import sys
import unittest
from pathlib import Path

from src.analyzer import (
    analyze_pair,
    detect_metric_deltas,
    detect_permit_changes,
    detect_weight_copy_persistence,
    diff_snapshots,
    render_diff_report,
    report_to_json,
)

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / "fixtures" / "sample_snapshot.json"
CURR = ROOT / "fixtures" / "sample_snapshot_next.json"


class TestDiffDetectors(unittest.TestCase):
    def setUp(self):
        self.prev = json.loads(PREV.read_text(encoding="utf-8"))
        self.curr = json.loads(CURR.read_text(encoding="utf-8"))

    def test_second_fixture_labeled_synthetic(self):
        self.assertIn("FIXTURE", self.curr["data_label"])
        self.assertGreater(self.curr["block"], self.prev["block"])

    def test_incentive_outlier_flagged_with_evidence(self):
        alerts = detect_metric_deltas(self.prev, self.curr)
        inc = [a for a in alerts if a.kind == "incentive_outlier"]
        self.assertEqual(len(inc), 1)
        self.assertEqual(inc[0].evidence["uid"], 3)
        self.assertEqual(inc[0].evidence["before"], 0.42)
        self.assertEqual(inc[0].evidence["after"], 0.85)
        self.assertEqual(inc[0].severity, "high")

    def test_small_moves_below_floor_not_flagged(self):
        alerts = detect_metric_deltas(self.prev, self.curr)
        uids = {a.evidence.get("uid") for a in alerts}
        self.assertNotIn(0, uids)
        self.assertNotIn(1, uids)

    def test_missing_metric_is_unknown_not_zero(self):
        prev = {"block": 1, "neurons": [{"uid": 0, "trust": 0.9}]}
        curr = {"block": 2, "neurons": [{"uid": 0}]}
        alerts = detect_metric_deltas(prev, curr)
        self.assertTrue(any(a.severity == "unknown" for a in alerts))
        self.assertFalse(any(a.kind == "metric_delta"
                             and a.severity != "unknown" for a in alerts))

    def test_permit_gained_and_lost(self):
        alerts = detect_permit_changes(self.prev, self.curr)
        by_uid = {a.evidence["uid"]: a for a in alerts
                  if a.kind == "permit_change" and a.severity != "unknown"}
        self.assertEqual(set(by_uid), {2, 4})
        self.assertFalse(by_uid[2].evidence["after"])   # lost
        self.assertTrue(by_uid[4].evidence["after"])    # gained

    def test_permit_unknown_when_missing(self):
        prev = {"block": 1, "neurons": [{"uid": 0, "validator_permit": True}]}
        curr = {"block": 2, "neurons": [{"uid": 0}]}
        alerts = detect_permit_changes(prev, curr)
        self.assertEqual([a.severity for a in alerts], ["unknown"])

    def test_weight_copy_persistence_flagged(self):
        alerts = detect_weight_copy_persistence(self.prev, self.curr)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(
            {alerts[0].evidence["uid_a"], alerts[0].evidence["uid_b"]}, {0, 1})

    def test_weight_copy_persistence_unknown_without_weights(self):
        lite = {"block": 9, "neurons": [{"uid": 0, "validator_permit": True}]}
        alerts = detect_weight_copy_persistence(self.prev, lite)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].severity, "unknown")
        self.assertFalse(alerts[0].evidence["current_has_weights"])

    def test_diff_summary(self):
        diff = diff_snapshots(self.prev, self.curr)
        self.assertEqual(diff["block_delta"], 720)
        self.assertEqual(diff["uids_added"], [5])
        self.assertEqual(diff["uids_removed"], [])
        self.assertEqual(diff["permit_gained"], [4])
        self.assertEqual(diff["permit_lost"], [2])
        self.assertEqual(diff["hotkey_changed"], [])
        top = diff["top_movers"][0]
        self.assertEqual((top["uid"], top["metric"]), (0, "stake"))

    def test_analyze_pair_combines_detectors(self):
        kinds = {a.kind for a in analyze_pair(self.prev, self.curr)}
        self.assertTrue({
            "weight_copy", "incentive_outlier", "permit_change",
            "weight_copy_persistence",
        } <= kinds)

    def test_markdown_diff_report_labels_fixture(self):
        text = render_diff_report(
            self.prev, self.curr, analyze_pair(self.prev, self.curr))
        self.assertIn("FIXTURE", text)
        self.assertIn("Permit gained: [4]", text)
        self.assertIn("## Top movers", text)

    def test_json_report_parses_with_diff(self):
        payload = json.loads(report_to_json(
            self.curr, analyze_pair(self.prev, self.curr), self.prev))
        self.assertEqual(payload["diff"]["block_delta"], 720)
        self.assertIn("FIXTURE", payload["data_label"])
        self.assertTrue(payload["alerts"])

    def test_cli_diff_json(self):
        result = subprocess.run(
            [sys.executable, "-m", "src.analyzer", str(CURR),
             "--previous", str(PREV), "--format", "json"],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["diff"]["uids_added"], [5])


if __name__ == "__main__":
    unittest.main()
