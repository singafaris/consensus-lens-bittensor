import json
import unittest
from pathlib import Path

from src.analyzer import (
    analyze,
    cosine_similarity,
    detect_stale,
    detect_weight_copy,
)

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "sample_snapshot.json"


class TestAnalyzer(unittest.TestCase):
    def setUp(self):
        self.snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_fixture_is_labeled_synthetic(self):
        self.assertIn("FIXTURE", self.snapshot["data_label"])

    def test_weight_copy_pair_flagged(self):
        alerts = detect_weight_copy(self.snapshot)
        high = [a for a in alerts if a.severity == "high"]
        self.assertEqual(len(high), 1)
        self.assertEqual({high[0].evidence["uid_a"], high[0].evidence["uid_b"]}, {0, 1})
        self.assertGreaterEqual(high[0].evidence["similarity"], 0.98)

    def test_weight_copy_unknown_without_weights(self):
        lite = {"block": 1, "neurons": [{"uid": 0, "validator_permit": True}]}
        alerts = detect_weight_copy(lite)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].severity, "unknown")

    def test_stale_validator_flagged_high(self):
        alerts = detect_stale(self.snapshot)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].evidence["uid"], 2)
        self.assertEqual(alerts[0].severity, "high")

    def test_trust_outlier_in_full_analysis(self):
        kinds = {(a.kind, a.evidence.get("uid")) for a in analyze(self.snapshot)}
        self.assertIn(("trust_outlier", 3), kinds)

    def test_cosine_similarity_edges(self):
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [1.0, 0.0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0)
        self.assertIsNone(cosine_similarity([0.0], [1.0]))
        self.assertIsNone(cosine_similarity([1.0], [1.0, 2.0]))


if __name__ == "__main__":
    unittest.main()
