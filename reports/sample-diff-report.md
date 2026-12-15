# Consensus Lens diff report

- NetUID: 999
- Blocks: 5000000 -> 5000720 (delta 720)
- Data label (before): FIXTURE - synthetic sample data, not a real subnet
- Data label (after): FIXTURE - synthetic sample data, not a real subnet (snapshot 2 of 2)
- Neurons: 5 -> 6
- UIDs added: [5]
- UIDs removed: none
- Permit gained: [4]
- Permit lost: [2]
- Hotkey changed for UID: none
- Alerts: 8 (high=4, medium=4)
- Thresholds: weight_copy>=0.98, staleness>2.0x tempo, trust_floor=0.5, metric_relative>=0.5, metric_floors[trust=0.15, incentive=0.2, validator_trust=0.15]
- Watchlist netuids: none (all netuids)

## Top movers

- UID 0 stake: 120000.0 -> 121000.0 (delta +1000.0)
- UID 1 stake: 90000.0 -> 90500.0 (delta +500.0)
- UID 3 emission: 3.0 -> 9.0 (delta +6.0)
- UID 2 emission: 5.0 -> 4.0 (delta -1.0)
- UID 0 emission: 10.0 -> 10.5 (delta +0.5)
- UID 3 incentive: 0.42 -> 0.85 (delta +0.43)
- UID 1 emission: 8.0 -> 8.2 (delta +0.2)
- UID 4 emission: 2.5 -> 2.4 (delta -0.1)
- UID 3 trust: 0.31 -> 0.22 (delta -0.09)
- UID 4 incentive: 0.35 -> 0.3 (delta -0.05)

## Alerts

- [high] weight_copy: Validator UID 0 and UID 1 have near-identical weight vectors (cosine similarity 1.0000 >= 0.98). Similarity evidence only; legitimate convergence is possible.
  evidence: {"block": 5000720, "similarity": 1.0, "threshold": 0.98, "uid_a": 0, "uid_b": 1}
- [medium] staleness: UID 2 last updated 2720 blocks ago (limit 720 = 2.0x tempo 360).
  evidence: {"block": 5000720, "lag_blocks": 2720, "tempo": 360, "uid": 2, "validator_permit": false}
- [medium] trust_outlier: UID 3 trust 0.220 below 0.5 while incentive is 0.8500.
  evidence: {"block": 5000720, "incentive": 0.85, "trust": 0.22, "uid": 3}
- [high] incentive_outlier: UID 3 incentive moved 0.4200 -> 0.8500 (delta +0.4300) between blocks 5000000 and 5000720.
  evidence: {"after": 0.85, "before": 0.42, "block_after": 5000720, "block_before": 5000000, "delta": 0.43, "floor": 0.2, "metric": "incentive", "relative_threshold": 0.5, "uid": 3}
- [medium] metric_delta: UID 4 validator_trust moved 0.0000 -> 0.6000 (delta +0.6000) between blocks 5000000 and 5000720.
  evidence: {"after": 0.6, "before": 0.0, "block_after": 5000720, "block_before": 5000000, "delta": 0.6, "floor": 0.15, "metric": "validator_trust", "relative_threshold": 0.5, "uid": 4}
- [high] permit_change: UID 2 lost a validator permit between blocks 5000000 and 5000720.
  evidence: {"after": false, "before": true, "block_after": 5000720, "block_before": 5000000, "uid": 2}
- [medium] permit_change: UID 4 gained a validator permit between blocks 5000000 and 5000720.
  evidence: {"after": true, "before": false, "block_after": 5000720, "block_before": 5000000, "uid": 4}
- [high] weight_copy_persistence: Validator UID 0 and UID 1 had near-identical weight vectors in both snapshots (blocks 5000000 and 5000720, threshold 0.98). Sustained similarity evidence only; legitimate convergence is possible.
  evidence: {"block_after": 5000720, "block_before": 5000000, "threshold": 0.98, "uid_a": 0, "uid_b": 1}
