# Architecture — Consensus Lens

## Design principles

1. **Read-only by construction.** No wallet, no signing, no extrinsics. The tool can never move funds or set weights; worst case it prints a wrong alert, and every alert carries reproducible evidence.
2. **Evidence over scores.** Each alert cites netuid, block numbers, UIDs/hotkeys, before/after values, and the threshold crossed. No opaque 0–100 health score as the headline.
3. **Unknown is not zero.** Missing metagraph fields (e.g. lite mode has no weights/bonds) disable the affected detector with an explicit note instead of fabricating values.
4. **Fixture-first.** All detectors run offline on labeled synthetic snapshots; live mode is an ingest adapter, not a rewrite.

## Components

```
            ┌──────────────────── ingest ────────────────────┐
 btcli JSON │  SDK metagraph (lite=False)   fixture JSON     │
 dump       └──────────────┬─────────────────────────────────┘
                           ▼
                  snapshot store (JSON files,
                  netuid/block keyed, append-only)
                           ▼
                  detectors (pure Python)
                  ├─ weight_copy: pairwise cosine similarity
                  │   of validator weight vectors + persistence
                  │   across consecutive snapshots
                  ├─ staleness: last_update lag vs tempo,
                  │   permit holders not setting weights
                  ├─ outliers: trust / incentive / emission
                  │   share deltas between snapshot pairs
                  └─ concentration: stake/emission share of
                      top neurons (context, not accusation)
                           ▼
                  report (Markdown + JSON)
                  └─ optional webhook/Telegram alert (later)
```

## Data model (snapshot)

Normalized subset of the metagraph, based on official docs
(https://guides.learnbittensor.org/subnets/metagraph):

- `netuid`, `network`, `block`, `tempo`, `blocks_since_last_step`
- per neuron: `uid`, `hotkey`, `coldkey`, `stake`, `rank`, `trust`,
  `validator_trust`, `consensus`, `incentive`, `emission`, `dividends`,
  `active`, `last_update`, `validator_permit`, `weights` (full mode only),
  `bonds` (full mode only)

Field names/units must be re-verified against the installed SDK version
before live mode ships; docs currently target SDK v10, and lite mode
excludes weights/bonds, which disables weight-copy detection.

## Detector notes

- **Weight-copy:** cosine similarity ≥ configurable threshold (default
  0.98) between two distinct validator-permit neurons, sustained over
  ≥ N consecutive snapshots, is flagged as *similarity evidence*, not
  proof of collusion — legitimate convergence is possible and the report
  says so.
- **Staleness:** `block - last_update` compared with subnet `tempo` and
  `activity_cutoff`; permit holders stale for multiple tempos are the
  headline case.
- **Outliers:** relative deltas with absolute floors to avoid noise on
  tiny values; single-snapshot spikes are marked lower confidence than
  sustained shifts.

## Roadmap to submission (by 12 Jan 2027 22:59 WIB)

1. Verify SDK install + one real testnet/mainnet metagraph snapshot
   (read-only) and pin field mapping with a recorded sample.
2. ~~Snapshot diffing across time~~ — done in fixture mode: metric/incentive
   deltas, permit changes, weight-copy persistence, diff summary,
   Markdown/JSON reports. Live snapshots still pending step 1.
3. ~~Config file for thresholds/watchlist netuids~~ — done:
   `ThresholdConfig` in `src/analyzer.py`, `--config` JSON with strict
   validation, defaults identical to the previous hard-coded values,
   thresholds echoed in reports, `config.example.json`, 31 tests total.
   Report polish remains.
4. README quickstart, demo video, pitch summary.
5. Optional if time: webhook alerts, multi-netuid scan.

## Risks

- SDK version drift changing metagraph fields → pin version, keep
  adapter thin, keep fixture tests as the contract.
- Public RPC rate limits → cache snapshots, default to lite mode except
  when weight-copy detection is requested.
- False-positive accusations → language stays "anomaly/similarity
  evidence", thresholds conservative, evidence always attached.
