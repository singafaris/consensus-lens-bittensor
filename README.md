# Consensus Lens — Bittensor Consensus Anomaly Monitor

**Track:** Developer Tools & Infrastructure — 2026 Bittensor Global Hackathon (HackQuest, host Federation)
**Status:** scaffold + fixture prototype (31 tests OK, re-verified 15 Dec 2026). **Live subnet integration is NOT yet tested.** HackQuest account verified, registered for the hackathon, solo project Consensus Lens created, draft submission saved; final submission not yet sent (deadline 12 Jan 2027 22:59 WIB).

## One-line pitch

Read-only monitoring that diffs subnet metagraph snapshots over time and flags consensus anomalies — weight-copying similarity, stale validators, trust/incentive outliers — with transparent, reproducible evidence instead of a black-box score.

## Why this, why now

The hackathon's Tools track explicitly asks for "monitoring and analytics: real-time visibility into subnet health, emissions, rankings, and consensus anomalies" and "performance evaluation" tooling. Generic subnet analytics dashboards already exist (including in this hackathon's project gallery), so Consensus Lens deliberately does **not** compete as another price/emission dashboard. Its wedge is anomaly evidence for subnet owners and validators:

1. **Weight-copy detection** — pairwise cosine similarity between validator weight vectors across snapshots; near-identical vectors from supposedly independent validators are flagged with the exact similarity and block range.
2. **Staleness & inactivity** — neurons whose `last_update` lags far behind the subnet tempo, validators with permits that stop setting weights.
3. **Trust/incentive outliers** — neurons whose trust, incentive, or emission share moves implausibly between consecutive snapshots.
4. **Snapshot diffing** — every alert cites block numbers and before/after values, so a subnet owner can reproduce it from chain data.

Everything is read-only: no wallet, no signing, no stake, no funds at risk. That matches the builder's existing work (airdrop-agent policy/approval model; Long Tail CoinGecko agent's transparent safety scoring with honest unknown-data handling).

## Three concepts considered

| # | Concept | Verdict |
|---|---------|---------|
| 1 | **Consensus Lens** — metagraph snapshot diffing + consensus anomaly alerts (weight-copy, stale validators, trust outliers) | **Chosen.** Read-only, fixture-testable today, demo-friendly, explicitly named in track scope, differentiated from generic analytics. |
| 2 | Local miner/validator simulation & stress-test framework | Rejected for now: similar projects already visible in the hackathon gallery (simulator/stress-lab style entries); heavier to make credible solo before 12 Jan. |
| 3 | Agent-safe subnet ops CLI (policy-bounded plan/execute wrapper) | Rejected: the current Bittensor SDK already ships a `Policy` guardrail primitive, so the wedge is thin and it needs wallet handling to demo convincingly. |

## How it works (planned)

- **Ingest:** Bittensor Python SDK metagraph (`lite=False` for weights/bonds) or `btcli subnets metagraph --json-output` dumps, stored as timestamped JSON snapshots per netuid. Fixture mode runs fully offline on labeled sample data.
- **Analyze:** pure-Python detectors (cosine similarity, staleness vs tempo, outlier deltas) with thresholds in config, each alert carrying evidence fields.
- **Report:** Markdown/JSON report per snapshot pair; optional Telegram/webhook alert later.
- **Honesty rules:** missing fields are reported as `unknown`, never read as zero; fixture data is always labeled; no live claim without a real snapshot run.

## Current scaffold

- `src/analyzer.py` — fixture-mode anomaly detectors, stdlib only:
  - single-snapshot: weight-copy similarity, stale neurons, trust outliers
  - cross-snapshot (`--previous`): incentive/metric delta outliers with
    absolute floors, validator-permit gained/lost, weight-copy persistence
    across both snapshots, structured diff summary (UIDs added/removed,
    permit changes, hotkey changes, top movers)
  - missing weights/metrics/permits report `unknown`, never zero
  - Markdown or JSON report (`--format json`), optional `--out <file>`
- `fixtures/sample_snapshot.json` + `fixtures/sample_snapshot_next.json` —
  clearly labeled synthetic metagraph-like snapshot pair (blocks
  5,000,000 → 5,000,720) exercising every detector.
- `reports/sample-diff-report.md` — generated fixture diff report
  (8 alerts: weight-copy + persistence, stale, trust + incentive outliers,
  permit lost/gained, validator-trust delta).
- `config.example.json` — detector threshold config with the default
  values (see "Threshold config" below).
- `tests/test_analyzer.py`, `tests/test_diff.py`, `tests/test_config.py`
  — 31 unit tests.
- `ARCHITECTURE.md`, `DEMO_PLAN.md`, `SUBMISSION_CHECKLIST.md`.

Run the fixture demo:

```bash
python3 -m src.analyzer fixtures/sample_snapshot.json
python3 -m src.analyzer fixtures/sample_snapshot_next.json \
  --previous fixtures/sample_snapshot.json
python3 -m src.analyzer fixtures/sample_snapshot_next.json \
  --previous fixtures/sample_snapshot.json --format json
python3 -m unittest discover -s tests -v
```

## Threshold config

Every detector threshold is configurable via a JSON file passed with
`--config`. Defaults are identical to the values previously hard-coded,
so a default run produces exactly the same fixture alerts; the effective
thresholds are echoed in every Markdown/JSON report as evidence.

| Key | Default | Meaning / valid range |
|---|---|---|
| `weight_copy_threshold` | `0.98` | Cosine similarity at/above which validator weight vectors flag; `(0, 1]` |
| `staleness_tempo_multiplier` | `2.0` | `last_update` lag limit as a multiple of tempo; `> 0` |
| `trust_floor` | `0.5` | Trust below this while earning incentive flags; `[0, 1]` |
| `metric_relative_threshold` | `0.5` | Relative move a metric delta must also clear; `>= 0` |
| `metric_floors` | `{"trust": 0.15, "incentive": 0.2, "validator_trust": 0.15}` | Absolute-delta floor per metric; each `>= 0`, merges per metric |
| `watchlist_netuids` | `[]` | Netuids of interest; empty = all. A snapshot outside the list warns on stderr but still analyzes |

Partial configs are allowed — omitted keys keep defaults, and
`metric_floors` merges per metric. Validation is strict and eager:
unknown keys/metrics, booleans, NaN/Infinity, out-of-range values, and
duplicate/negative watchlist netuids are hard errors (CLI exit 2), never
silently clamped, because a quietly wrong threshold yields quietly wrong
alerts.

```bash
python3 -m src.analyzer --show-default-config   # print defaults as JSON
cp config.example.json config.json              # then edit values
python3 -m src.analyzer fixtures/sample_snapshot_next.json \
  --previous fixtures/sample_snapshot.json --config config.json
```

## Not yet done / not claimed

- No live metagraph sync has been run; SDK field names must be verified against the installed SDK version (docs are built against SDK v10) before any live claim.
- No HackQuest account, registration, team, or submission exists yet.
- Prize chain for USDC payout is not stated on the official page — confirm with organizers if we win.

## Hackathon facts (official page, checked 11 Dec 2026)

- Dates 27 Nov 2026 – 12 Jan 2027; deadlines UTC+8; submission/roster lock **12 Jan 2027 23:59 UTC+8 = 22:59 WIB**.
- Total pool $17,000: Build a Subnet $11,000; Developer Tools & Infrastructure $3,000; Build with Subnets $3,000.
- Submission needs: project overview + track, open-source GitHub repo with setup docs, working prototype/PoC, demo video or live walkthrough, short pitch (deck or written GTM summary). Testnet NetUID deployment is required only for Track 1.
- Eligibility: worldwide, 18+, subject to local laws/sanctions; team 1–5, one team/project per participant.
- Pre-existing projects allowed only with clear disclosure; judges evaluate new work built during the hackathon.
- Prizes: on-chain USDC within 30 days of winner announcement, subject to KYC/sanctions verification; recipient provides a valid wallet address. **USDC chain not stated.**
- Judges include Bitstarter, General Tensor, Yuma Group, plus subnet representatives.
