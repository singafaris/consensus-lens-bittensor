"""Consensus Lens fixture-mode anomaly detectors.

Read-only, stdlib-only. Operates on a normalized metagraph-like snapshot
JSON. This is a scaffold prototype: live Bittensor SDK ingest is not yet
implemented or tested, and fixture data must stay labeled as synthetic.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Alert:
    kind: str
    severity: str
    message: str
    evidence: dict = field(default_factory=dict)


# --- Threshold configuration -------------------------------------------------
# Every detector threshold lives here, with defaults identical to the values
# hard-coded before this config existed, so default runs (and the fixture
# reports) are unchanged. Config is validated eagerly: an invalid value is a
# hard error, never silently clamped or ignored, because a quietly wrong
# threshold would produce quietly wrong alerts.

DEFAULT_METRIC_FLOORS = {"trust": 0.15, "incentive": 0.2,
                         "validator_trust": 0.15}


def _validate_number(name: str, value, *, minimum: float,
                     exclusive_minimum: bool = False,
                     maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if exclusive_minimum and number <= minimum:
        raise ValueError(f"{name} must be > {minimum}, got {number}")
    if not exclusive_minimum and number < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {number}")
    if maximum is not None and number > maximum:
        raise ValueError(f"{name} must be <= {maximum}, got {number}")
    return number


@dataclass(frozen=True)
class ThresholdConfig:
    """Detector thresholds plus an optional netuid watchlist.

    Defaults preserve the pre-config behavior exactly:
    weight-copy cosine >= 0.98, staleness lag > 2x tempo, trust outlier
    below 0.5, metric deltas clearing per-metric absolute floors and a
    50% relative move.
    """

    weight_copy_threshold: float = 0.98
    staleness_tempo_multiplier: float = 2.0
    trust_floor: float = 0.5
    metric_relative_threshold: float = 0.5
    metric_floors: dict = field(
        default_factory=lambda: dict(DEFAULT_METRIC_FLOORS))
    watchlist_netuids: tuple = ()

    def __post_init__(self):
        object.__setattr__(self, "weight_copy_threshold", _validate_number(
            "weight_copy_threshold", self.weight_copy_threshold,
            minimum=0.0, exclusive_minimum=True, maximum=1.0))
        object.__setattr__(self, "staleness_tempo_multiplier",
                           _validate_number(
                               "staleness_tempo_multiplier",
                               self.staleness_tempo_multiplier,
                               minimum=0.0, exclusive_minimum=True))
        object.__setattr__(self, "trust_floor", _validate_number(
            "trust_floor", self.trust_floor, minimum=0.0, maximum=1.0))
        object.__setattr__(self, "metric_relative_threshold",
                           _validate_number(
                               "metric_relative_threshold",
                               self.metric_relative_threshold, minimum=0.0))
        if not isinstance(self.metric_floors, dict):
            raise ValueError("metric_floors must be an object mapping "
                             f"metric name to floor, got "
                             f"{self.metric_floors!r}")
        unknown = sorted(set(self.metric_floors) - set(DEFAULT_METRIC_FLOORS))
        if unknown:
            raise ValueError(
                f"metric_floors has unknown metric(s) {unknown}; known "
                f"metrics: {sorted(DEFAULT_METRIC_FLOORS)}")
        floors = dict(DEFAULT_METRIC_FLOORS)
        for metric, floor in self.metric_floors.items():
            floors[metric] = _validate_number(
                f"metric_floors.{metric}", floor, minimum=0.0)
        object.__setattr__(self, "metric_floors", floors)
        if isinstance(self.watchlist_netuids, (str, bytes)) or not isinstance(
                self.watchlist_netuids, (list, tuple)):
            raise ValueError("watchlist_netuids must be a list of netuid "
                             f"integers, got {self.watchlist_netuids!r}")
        watchlist = []
        for netuid in self.watchlist_netuids:
            if isinstance(netuid, bool) or not isinstance(netuid, int):
                raise ValueError("watchlist_netuids entries must be "
                                 f"integers, got {netuid!r}")
            if netuid < 0:
                raise ValueError("watchlist_netuids entries must be "
                                 f">= 0, got {netuid}")
            if netuid in watchlist:
                raise ValueError(f"watchlist_netuids has duplicate "
                                 f"netuid {netuid}")
            watchlist.append(netuid)
        object.__setattr__(self, "watchlist_netuids", tuple(watchlist))

    def to_dict(self) -> dict:
        return {
            "weight_copy_threshold": self.weight_copy_threshold,
            "staleness_tempo_multiplier": self.staleness_tempo_multiplier,
            "trust_floor": self.trust_floor,
            "metric_relative_threshold": self.metric_relative_threshold,
            "metric_floors": dict(self.metric_floors),
            "watchlist_netuids": list(self.watchlist_netuids),
        }

    @classmethod
    def from_dict(cls, data) -> "ThresholdConfig":
        if not isinstance(data, dict):
            raise ValueError(f"threshold config must be a JSON object, "
                             f"got {data!r}")
        known = {
            "weight_copy_threshold", "staleness_tempo_multiplier",
            "trust_floor", "metric_relative_threshold", "metric_floors",
            "watchlist_netuids",
        }
        unknown = sorted(set(data) - known)
        if unknown:
            raise ValueError(
                f"threshold config has unknown key(s) {unknown}; known "
                f"keys: {sorted(known)}")
        return cls(**data)


DEFAULT_CONFIG = ThresholdConfig()


def load_threshold_config(path) -> ThresholdConfig:
    """Load and validate a threshold config JSON file.

    Partial configs are allowed: omitted keys keep their defaults, and
    `metric_floors` merges per metric. Raises ValueError with a readable
    message for unreadable, unparsable, or invalid files.
    """
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read threshold config {path}: {exc}") \
            from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"threshold config {path} is not valid JSON: "
                         f"{exc}") from exc
    try:
        return ThresholdConfig.from_dict(data)
    except ValueError as exc:
        raise ValueError(f"invalid threshold config {path}: {exc}") from exc


def cosine_similarity(a: list[float], b: list[float]) -> float | None:
    if len(a) != len(b) or not a:
        return None
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return None
    return dot / (norm_a * norm_b)


def detect_weight_copy(snapshot: dict, threshold: float | None = None,
                       config: ThresholdConfig | None = None) -> list[Alert]:
    if threshold is None:
        threshold = (config or DEFAULT_CONFIG).weight_copy_threshold
    threshold = _validate_number(
        "weight_copy_threshold", threshold,
        minimum=0.0, exclusive_minimum=True, maximum=1.0)
    neurons = snapshot.get("neurons", [])
    validators = [
        n for n in neurons
        if n.get("validator_permit") and isinstance(n.get("weights"), list)
    ]
    if len(validators) < 2:
        return [Alert(
            kind="weight_copy",
            severity="unknown",
            message="Weight-copy detection unavailable: fewer than 2 "
                    "validator weight vectors in snapshot (lite mode?).",
            evidence={"validators_with_weights": len(validators)},
        )]
    alerts: list[Alert] = []
    for i, left in enumerate(validators):
        for right in validators[i + 1:]:
            sim = cosine_similarity(left["weights"], right["weights"])
            if sim is not None and sim >= threshold:
                alerts.append(Alert(
                    kind="weight_copy",
                    severity="high",
                    message=(
                        f"Validator UID {left['uid']} and UID {right['uid']} "
                        f"have near-identical weight vectors "
                        f"(cosine similarity {sim:.4f} >= {threshold}). "
                        "Similarity evidence only; legitimate convergence "
                        "is possible."
                    ),
                    evidence={
                        "uid_a": left["uid"],
                        "uid_b": right["uid"],
                        "similarity": round(sim, 6),
                        "threshold": threshold,
                        "block": snapshot.get("block"),
                    },
                ))
    return alerts


def detect_stale(snapshot: dict, tempo_multiplier: float | None = None,
                 config: ThresholdConfig | None = None) -> list[Alert]:
    if tempo_multiplier is None:
        tempo_multiplier = (config or DEFAULT_CONFIG) \
            .staleness_tempo_multiplier
    tempo_multiplier = _validate_number(
        "staleness_tempo_multiplier", tempo_multiplier,
        minimum=0.0, exclusive_minimum=True)
    block = snapshot.get("block")
    tempo = snapshot.get("tempo")
    if not isinstance(block, int) or not isinstance(tempo, int) or tempo <= 0:
        return [Alert(
            kind="staleness",
            severity="unknown",
            message="Staleness detection unavailable: block/tempo missing.",
            evidence={"block": block, "tempo": tempo},
        )]
    limit = tempo * tempo_multiplier
    alerts: list[Alert] = []
    for neuron in snapshot.get("neurons", []):
        last = neuron.get("last_update")
        if not isinstance(last, int):
            continue
        lag = block - last
        if lag > limit:
            severity = "high" if neuron.get("validator_permit") else "medium"
            alerts.append(Alert(
                kind="staleness",
                severity=severity,
                message=(
                    f"UID {neuron['uid']} last updated {lag} blocks ago "
                    f"(limit {limit:.0f} = {tempo_multiplier}x tempo "
                    f"{tempo})"
                    + (" while holding a validator permit."
                       if neuron.get("validator_permit") else ".")
                ),
                evidence={
                    "uid": neuron["uid"],
                    "lag_blocks": lag,
                    "tempo": tempo,
                    "validator_permit": bool(neuron.get("validator_permit")),
                    "block": block,
                },
            ))
    return alerts


def detect_trust_outliers(snapshot: dict, floor: float | None = None,
                          config: ThresholdConfig | None = None
                          ) -> list[Alert]:
    if floor is None:
        floor = (config or DEFAULT_CONFIG).trust_floor
    floor = _validate_number("trust_floor", floor, minimum=0.0, maximum=1.0)
    """Single-snapshot placeholder: flag very low trust with high incentive.

    Cross-snapshot delta detection is planned; until then this only marks
    neurons whose trust is below `floor` while still receiving incentive.
    """
    alerts: list[Alert] = []
    for neuron in snapshot.get("neurons", []):
        trust = neuron.get("trust")
        incentive = neuron.get("incentive")
        if isinstance(trust, (int, float)) and isinstance(incentive, (int, float)):
            if trust < floor and incentive > 0:
                alerts.append(Alert(
                    kind="trust_outlier",
                    severity="medium",
                    message=(
                        f"UID {neuron['uid']} trust {trust:.3f} below "
                        f"{floor} while incentive is {incentive:.4f}."
                    ),
                    evidence={
                        "uid": neuron["uid"],
                        "trust": trust,
                        "incentive": incentive,
                        "block": snapshot.get("block"),
                    },
                ))
    return alerts


def _by_uid(snapshot: dict) -> dict:
    return {
        n["uid"]: n
        for n in snapshot.get("neurons", [])
        if isinstance(n.get("uid"), int)
    }


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


# Absolute-delta floors per metric; a move must clear the floor AND the
# relative threshold (when the previous value is non-zero) to alert.
# Kept as a module constant for compatibility; the live values come from
# ThresholdConfig.metric_floors.
METRIC_FLOORS = dict(DEFAULT_METRIC_FLOORS)


def detect_metric_deltas(
    previous: dict, current: dict, relative_threshold: float | None = None,
    config: ThresholdConfig | None = None,
) -> list[Alert]:
    """Flag implausible trust/incentive moves between two snapshots.

    Missing values are skipped and counted as unknown, never read as zero.
    """
    cfg = config or DEFAULT_CONFIG
    if relative_threshold is None:
        relative_threshold = cfg.metric_relative_threshold
    relative_threshold = _validate_number(
        "metric_relative_threshold", relative_threshold, minimum=0.0)
    prev, curr = _by_uid(previous), _by_uid(current)
    alerts: list[Alert] = []
    unknown = 0
    for uid in sorted(prev.keys() & curr.keys()):
        for metric, floor in cfg.metric_floors.items():
            before, after = prev[uid].get(metric), curr[uid].get(metric)
            if not _is_number(before) or not _is_number(after):
                unknown += 1
                continue
            delta = after - before
            if abs(delta) < floor:
                continue
            if before != 0 and abs(delta) / abs(before) < relative_threshold:
                continue
            kind = "incentive_outlier" if metric == "incentive" else "metric_delta"
            alerts.append(Alert(
                kind=kind,
                severity="high" if metric == "incentive" and delta > 0 else "medium",
                message=(
                    f"UID {uid} {metric} moved {before:.4f} -> {after:.4f} "
                    f"(delta {delta:+.4f}) between blocks "
                    f"{previous.get('block')} and {current.get('block')}."
                ),
                evidence={
                    "uid": uid, "metric": metric, "before": before,
                    "after": after, "delta": round(delta, 6),
                    "floor": floor, "relative_threshold": relative_threshold,
                    "block_before": previous.get("block"),
                    "block_after": current.get("block"),
                },
            ))
    if unknown:
        alerts.append(Alert(
            kind="metric_delta", severity="unknown",
            message=f"{unknown} metric value(s) missing across snapshots; "
                    "those deltas are unknown, not zero.",
            evidence={"unknown_values": unknown},
        ))
    return alerts


def detect_permit_changes(previous: dict, current: dict) -> list[Alert]:
    prev, curr = _by_uid(previous), _by_uid(current)
    alerts: list[Alert] = []
    unknown = 0
    for uid in sorted(prev.keys() & curr.keys()):
        before = prev[uid].get("validator_permit")
        after = curr[uid].get("validator_permit")
        if not isinstance(before, bool) or not isinstance(after, bool):
            unknown += 1
            continue
        if before == after:
            continue
        gained = after and not before
        alerts.append(Alert(
            kind="permit_change",
            severity="medium" if gained else "high",
            message=(
                f"UID {uid} {'gained' if gained else 'lost'} a validator "
                f"permit between blocks {previous.get('block')} and "
                f"{current.get('block')}."
            ),
            evidence={
                "uid": uid, "before": before, "after": after,
                "block_before": previous.get("block"),
                "block_after": current.get("block"),
            },
        ))
    if unknown:
        alerts.append(Alert(
            kind="permit_change", severity="unknown",
            message=f"Validator permit unknown for {unknown} UID(s) in one "
                    "of the snapshots; change not assessed.",
            evidence={"unknown_uids": unknown},
        ))
    return alerts


def _similar_pairs(snapshot: dict, threshold: float) -> set[tuple[int, int]] | None:
    validators = [
        n for n in snapshot.get("neurons", [])
        if n.get("validator_permit") and isinstance(n.get("weights"), list)
        and isinstance(n.get("uid"), int)
    ]
    if len(validators) < 2:
        return None
    pairs = set()
    for i, left in enumerate(validators):
        for right in validators[i + 1:]:
            sim = cosine_similarity(left["weights"], right["weights"])
            if sim is not None and sim >= threshold:
                pairs.add(tuple(sorted((left["uid"], right["uid"]))))
    return pairs


def detect_weight_copy_persistence(
    previous: dict, current: dict, threshold: float | None = None,
    config: ThresholdConfig | None = None,
) -> list[Alert]:
    """Pairs near-identical in BOTH snapshots are stronger evidence."""
    if threshold is None:
        threshold = (config or DEFAULT_CONFIG).weight_copy_threshold
    threshold = _validate_number(
        "weight_copy_threshold", threshold,
        minimum=0.0, exclusive_minimum=True, maximum=1.0)
    before = _similar_pairs(previous, threshold)
    after = _similar_pairs(current, threshold)
    if before is None or after is None:
        return [Alert(
            kind="weight_copy_persistence", severity="unknown",
            message="Persistence unknown: weight vectors missing in one "
                    "snapshot (lite mode?). Not read as 'no copying'.",
            evidence={
                "previous_has_weights": before is not None,
                "current_has_weights": after is not None,
            },
        )]
    return [
        Alert(
            kind="weight_copy_persistence", severity="high",
            message=(
                f"Validator UID {a} and UID {b} had near-identical weight "
                f"vectors in both snapshots (blocks "
                f"{previous.get('block')} and {current.get('block')}, "
                f"threshold {threshold}). Sustained similarity evidence "
                "only; legitimate convergence is possible."
            ),
            evidence={
                "uid_a": a, "uid_b": b, "threshold": threshold,
                "block_before": previous.get("block"),
                "block_after": current.get("block"),
            },
        )
        for a, b in sorted(before & after)
    ]


def diff_snapshots(previous: dict, current: dict) -> dict:
    """Structured two-snapshot diff summary; unknown stays unknown."""
    prev, curr = _by_uid(previous), _by_uid(current)
    movers = []
    for uid in sorted(prev.keys() & curr.keys()):
        for metric in ("trust", "incentive", "emission", "stake"):
            before, after = prev[uid].get(metric), curr[uid].get(metric)
            if _is_number(before) and _is_number(after) and after != before:
                movers.append({
                    "uid": uid, "metric": metric, "before": before,
                    "after": after, "delta": round(after - before, 6),
                })
    movers.sort(key=lambda m: abs(m["delta"]), reverse=True)
    block_before, block_after = previous.get("block"), current.get("block")
    return {
        "netuid": current.get("netuid", previous.get("netuid")),
        "block_before": block_before,
        "block_after": block_after,
        "block_delta": (
            block_after - block_before
            if isinstance(block_before, int) and isinstance(block_after, int)
            else None
        ),
        "data_label_before": previous.get("data_label", "unlabeled"),
        "data_label_after": current.get("data_label", "unlabeled"),
        "neurons_before": len(prev),
        "neurons_after": len(curr),
        "uids_added": sorted(curr.keys() - prev.keys()),
        "uids_removed": sorted(prev.keys() - curr.keys()),
        "permit_gained": sorted(
            uid for uid in prev.keys() & curr.keys()
            if prev[uid].get("validator_permit") is False
            and curr[uid].get("validator_permit") is True
        ),
        "permit_lost": sorted(
            uid for uid in prev.keys() & curr.keys()
            if prev[uid].get("validator_permit") is True
            and curr[uid].get("validator_permit") is False
        ),
        "hotkey_changed": sorted(
            uid for uid in prev.keys() & curr.keys()
            if prev[uid].get("hotkey") and curr[uid].get("hotkey")
            and prev[uid]["hotkey"] != curr[uid]["hotkey"]
        ),
        "top_movers": movers[:10],
    }


def analyze(snapshot: dict,
            config: ThresholdConfig | None = None) -> list[Alert]:
    cfg = config or DEFAULT_CONFIG
    return (
        detect_weight_copy(snapshot, config=cfg)
        + detect_stale(snapshot, config=cfg)
        + detect_trust_outliers(snapshot, config=cfg)
    )


def analyze_pair(previous: dict, current: dict,
                 config: ThresholdConfig | None = None) -> list[Alert]:
    """Current-snapshot detectors plus cross-snapshot detectors."""
    cfg = config or DEFAULT_CONFIG
    return (
        analyze(current, config=cfg)
        + detect_metric_deltas(previous, current, config=cfg)
        + detect_permit_changes(previous, current)
        + detect_weight_copy_persistence(previous, current, config=cfg)
    )


def _alert_lines(alerts: list[Alert]) -> list[str]:
    if not alerts:
        return ["No anomalies detected by current detectors."]
    lines = []
    for alert in alerts:
        lines.append(f"- [{alert.severity}] {alert.kind}: {alert.message}")
        lines.append(f"  evidence: {json.dumps(alert.evidence, sort_keys=True)}")
    return lines


def _severity_summary(alerts: list[Alert]) -> str:
    counts = Counter(a.severity for a in alerts)
    return ", ".join(
        f"{sev}={counts[sev]}" for sev in ("high", "medium", "unknown")
        if counts[sev]
    ) or "none"


def _threshold_lines(config: ThresholdConfig | None) -> list[str]:
    cfg = config or DEFAULT_CONFIG
    floors = ", ".join(f"{metric}={floor}"
                       for metric, floor in cfg.metric_floors.items())
    watchlist = (", ".join(str(n) for n in cfg.watchlist_netuids)
                 if cfg.watchlist_netuids else "none (all netuids)")
    return [
        f"- Thresholds: weight_copy>={cfg.weight_copy_threshold}, "
        f"staleness>{cfg.staleness_tempo_multiplier}x tempo, "
        f"trust_floor={cfg.trust_floor}, "
        f"metric_relative>={cfg.metric_relative_threshold}, "
        f"metric_floors[{floors}]",
        f"- Watchlist netuids: {watchlist}",
    ]


def render_report(snapshot: dict, alerts: list[Alert],
                  config: ThresholdConfig | None = None) -> str:
    lines = [
        "# Consensus Lens report",
        "",
        f"- NetUID: {snapshot.get('netuid', 'unknown')}",
        f"- Network: {snapshot.get('network', 'unknown')}",
        f"- Block: {snapshot.get('block', 'unknown')}",
        f"- Data label: {snapshot.get('data_label', 'unlabeled')}",
        f"- Alerts: {len(alerts)} ({_severity_summary(alerts)})",
    ]
    lines += _threshold_lines(config)
    lines += [
        "",
        "## Alerts",
        "",
    ]
    lines += _alert_lines(alerts)
    return "\n".join(lines) + "\n"


def render_diff_report(previous: dict, current: dict,
                       alerts: list[Alert],
                       config: ThresholdConfig | None = None) -> str:
    diff = diff_snapshots(previous, current)
    lines = [
        "# Consensus Lens diff report",
        "",
        f"- NetUID: {diff['netuid'] if diff['netuid'] is not None else 'unknown'}",
        f"- Blocks: {diff['block_before']} -> {diff['block_after']} "
        f"(delta {diff['block_delta']})",
        f"- Data label (before): {diff['data_label_before']}",
        f"- Data label (after): {diff['data_label_after']}",
        f"- Neurons: {diff['neurons_before']} -> {diff['neurons_after']}",
        f"- UIDs added: {diff['uids_added'] or 'none'}",
        f"- UIDs removed: {diff['uids_removed'] or 'none'}",
        f"- Permit gained: {diff['permit_gained'] or 'none'}",
        f"- Permit lost: {diff['permit_lost'] or 'none'}",
        f"- Hotkey changed for UID: {diff['hotkey_changed'] or 'none'}",
        f"- Alerts: {len(alerts)} ({_severity_summary(alerts)})",
    ]
    lines += _threshold_lines(config)
    lines += [
        "",
        "## Top movers",
        "",
    ]
    if diff["top_movers"]:
        lines += [
            f"- UID {m['uid']} {m['metric']}: {m['before']} -> "
            f"{m['after']} (delta {m['delta']:+})"
            for m in diff["top_movers"]
        ]
    else:
        lines.append("No metric movement between snapshots.")
    lines += ["", "## Alerts", ""]
    lines += _alert_lines(alerts)
    return "\n".join(lines) + "\n"


def report_to_json(snapshot: dict, alerts: list[Alert],
                   previous: dict | None = None,
                   config: ThresholdConfig | None = None) -> str:
    payload = {
        "tool": "consensus-lens",
        "netuid": snapshot.get("netuid"),
        "network": snapshot.get("network"),
        "block": snapshot.get("block"),
        "data_label": snapshot.get("data_label", "unlabeled"),
        "thresholds": (config or DEFAULT_CONFIG).to_dict(),
        "alert_counts": dict(Counter(a.severity for a in alerts)),
        "alerts": [asdict(a) for a in alerts],
    }
    if previous is not None:
        payload["diff"] = diff_snapshots(previous, snapshot)
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="consensus-lens",
        description="Read-only Bittensor consensus anomaly detectors "
                    "(fixture mode; live ingest not yet tested).",
    )
    parser.add_argument("snapshot", nargs="?",
                        help="current snapshot JSON")
    parser.add_argument("--previous",
                        help="earlier snapshot JSON for diff detectors")
    parser.add_argument("--config",
                        help="threshold config JSON (partial allowed; "
                             "omitted keys keep defaults)")
    parser.add_argument("--show-default-config", action="store_true",
                        help="print the default threshold config JSON "
                             "and exit")
    parser.add_argument("--format", choices=("markdown", "json"),
                        default="markdown")
    parser.add_argument("--out", help="write report to this file")
    args = parser.parse_args(argv[1:])

    if args.show_default_config:
        print(json.dumps(DEFAULT_CONFIG.to_dict(), indent=2,
                         sort_keys=True))
        return 0
    if not args.snapshot:
        parser.error("snapshot is required unless --show-default-config "
                     "is given")
    config = DEFAULT_CONFIG
    if args.config:
        try:
            config = load_threshold_config(args.config)
        except ValueError as exc:
            parser.error(str(exc))

    current = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    previous = (
        json.loads(Path(args.previous).read_text(encoding="utf-8"))
        if args.previous else None
    )
    if config.watchlist_netuids and \
            current.get("netuid") not in config.watchlist_netuids:
        print(f"warning: snapshot netuid {current.get('netuid')} is not "
              f"in watchlist {list(config.watchlist_netuids)}; analyzing "
              "anyway", file=sys.stderr)
    alerts = (analyze_pair(previous, current, config=config) if previous
              else analyze(current, config=config))
    if args.format == "json":
        output = report_to_json(current, alerts, previous, config=config)
    elif previous:
        output = render_diff_report(previous, current, alerts, config=config)
    else:
        output = render_report(current, alerts, config=config)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
