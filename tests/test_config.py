import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.analyzer import (
    DEFAULT_CONFIG,
    ThresholdConfig,
    analyze,
    analyze_pair,
    detect_metric_deltas,
    detect_stale,
    detect_trust_outliers,
    detect_weight_copy,
    load_threshold_config,
    render_diff_report,
    render_report,
    report_to_json,
)

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / "fixtures" / "sample_snapshot.json"
CURR = ROOT / "fixtures" / "sample_snapshot_next.json"
EXAMPLE = ROOT / "config.example.json"


class TestThresholdConfig(unittest.TestCase):
    def setUp(self):
        self.prev = json.loads(PREV.read_text(encoding="utf-8"))
        self.curr = json.loads(CURR.read_text(encoding="utf-8"))

    def test_defaults_match_pre_config_values(self):
        self.assertEqual(DEFAULT_CONFIG.weight_copy_threshold, 0.98)
        self.assertEqual(DEFAULT_CONFIG.staleness_tempo_multiplier, 2.0)
        self.assertEqual(DEFAULT_CONFIG.trust_floor, 0.5)
        self.assertEqual(DEFAULT_CONFIG.metric_relative_threshold, 0.5)
        self.assertEqual(DEFAULT_CONFIG.metric_floors, {
            "trust": 0.15, "incentive": 0.2, "validator_trust": 0.15})
        self.assertEqual(DEFAULT_CONFIG.watchlist_netuids, ())

    def test_example_config_file_equals_defaults(self):
        self.assertEqual(load_threshold_config(EXAMPLE), DEFAULT_CONFIG)

    def test_default_config_fixture_results_unchanged(self):
        # Same alert kinds/count as before config existed: 3 single, 8 diff.
        self.assertEqual(len(analyze(self.prev)), 3)
        self.assertEqual(len(analyze(self.prev, config=DEFAULT_CONFIG)), 3)
        alerts = analyze_pair(self.prev, self.curr, config=DEFAULT_CONFIG)
        self.assertEqual(len(alerts), 8)
        self.assertEqual(
            [(a.kind, a.severity) for a in alerts],
            [(a.kind, a.severity)
             for a in analyze_pair(self.prev, self.curr)])

    def test_partial_config_keeps_other_defaults(self):
        config = ThresholdConfig.from_dict({"trust_floor": 0.1})
        self.assertEqual(config.trust_floor, 0.1)
        self.assertEqual(config.weight_copy_threshold, 0.98)
        self.assertEqual(config.metric_floors["incentive"], 0.2)

    def test_partial_metric_floors_merge_per_metric(self):
        config = ThresholdConfig.from_dict(
            {"metric_floors": {"incentive": 0.9}})
        self.assertEqual(config.metric_floors, {
            "trust": 0.15, "incentive": 0.9, "validator_trust": 0.15})

    def test_custom_thresholds_change_detector_behavior(self):
        relaxed = ThresholdConfig(
            staleness_tempo_multiplier=1000.0, trust_floor=0.0)
        self.assertEqual(detect_stale(self.prev, config=relaxed), [])
        self.assertEqual(
            detect_trust_outliers(self.prev, config=relaxed), [])
        strict_floors = ThresholdConfig.from_dict(
            {"metric_floors": {"incentive": 10.0,
                               "validator_trust": 10.0,
                               "trust": 10.0}})
        kinds = {a.kind for a in detect_metric_deltas(
            self.prev, self.curr, config=strict_floors)}
        self.assertNotIn("incentive_outlier", kinds)
        # Explicit per-call argument still wins over config.
        self.assertEqual(
            len(detect_weight_copy(self.prev, threshold=0.999)), 1)
        self.assertEqual(
            len(detect_weight_copy(self.prev, threshold=1.0)), 0)

    def test_validation_rejects_bad_values(self):
        bad = [
            {"weight_copy_threshold": 0},
            {"weight_copy_threshold": 1.01},
            {"weight_copy_threshold": True},
            {"weight_copy_threshold": "0.98"},
            {"staleness_tempo_multiplier": 0},
            {"staleness_tempo_multiplier": -1},
            {"trust_floor": -0.1},
            {"trust_floor": 1.1},
            {"metric_relative_threshold": -0.5},
            {"metric_relative_threshold": math.inf},
            {"trust_floor": math.nan},
            {"metric_floors": {"emission": 0.1}},
            {"metric_floors": {"trust": -1}},
            {"metric_floors": [0.15]},
            {"watchlist_netuids": [-1]},
            {"watchlist_netuids": [1, 1]},
            {"watchlist_netuids": [True]},
            {"watchlist_netuids": "1,2"},
            {"unknown_key": 1},
        ]
        for data in bad:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    ThresholdConfig.from_dict(data)
        with self.assertRaises(ValueError):
            ThresholdConfig.from_dict([1, 2])
        with self.assertRaises(ValueError):
            detect_weight_copy(self.prev, threshold=2.0)

    def test_load_config_file_errors_are_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "broken.json"
            broken.write_text("{not json", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not valid JSON"):
                load_threshold_config(broken)
            invalid = Path(tmp) / "invalid.json"
            invalid.write_text('{"trust_floor": 9}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "trust_floor"):
                load_threshold_config(invalid)
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_threshold_config(Path(tmp) / "missing.json")
            partial = Path(tmp) / "partial.json"
            partial.write_text('{"watchlist_netuids": [1, 4]}',
                               encoding="utf-8")
            config = load_threshold_config(partial)
            self.assertEqual(config.watchlist_netuids, (1, 4))
            self.assertEqual(config.trust_floor, 0.5)

    def test_reports_echo_thresholds(self):
        config = ThresholdConfig(trust_floor=0.25, watchlist_netuids=(1,))
        text = render_report(self.prev, analyze(self.prev, config=config),
                             config=config)
        self.assertIn("trust_floor=0.25", text)
        self.assertIn("Watchlist netuids: 1", text)
        diff_text = render_diff_report(
            self.prev, self.curr,
            analyze_pair(self.prev, self.curr, config=config),
            config=config)
        self.assertIn("weight_copy>=0.98", diff_text)
        payload = json.loads(report_to_json(
            self.curr, analyze_pair(self.prev, self.curr, config=config),
            self.prev, config=config))
        self.assertEqual(payload["thresholds"]["trust_floor"], 0.25)
        self.assertEqual(payload["thresholds"]["watchlist_netuids"], [1])
        self.assertEqual(
            payload["thresholds"]["metric_floors"]["incentive"], 0.2)

    def test_cli_show_default_config(self):
        result = subprocess.run(
            [sys.executable, "-m", "src.analyzer",
             "--show-default-config"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout),
                         DEFAULT_CONFIG.to_dict())

    def test_cli_config_file_and_watchlist_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            config_path.write_text(
                json.dumps({"trust_floor": 0.0,
                            "watchlist_netuids": [998]}),
                encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "src.analyzer", str(PREV),
                 "--config", str(config_path), "--format", "json"],
                cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("not in watchlist", result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["thresholds"]["trust_floor"], 0.0)
            kinds = {a["kind"] for a in payload["alerts"]}
            self.assertNotIn("trust_outlier", kinds)

    def test_cli_invalid_config_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            config_path.write_text('{"weight_copy_threshold": 7}',
                                   encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "src.analyzer", str(PREV),
                 "--config", str(config_path)],
                cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 2)
            self.assertIn("weight_copy_threshold", result.stderr)


if __name__ == "__main__":
    unittest.main()
