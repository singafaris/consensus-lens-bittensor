# Live Verification Plan — Consensus Lens

Status: **plan only. No live query has been run.** The Bittensor SDK is not
installed in the current environment (`import bittensor` fails), no account,
registration, wallet, signing, or credential is involved, and nothing in
this document is evidence of a working live integration. Fixture mode
(19 tests OK, re-run while writing this plan) remains the only tested path.

Goal: verify, against the actually installed SDK version, that one
read-only metagraph snapshot can be normalized into the exact JSON shape
`src/analyzer.py` already consumes — then record that sample as evidence
before any live claim is made in the README, demo, or submission.

Official reference checked 11 Dec 2026:
[The Subnet Metagraph](https://guides.learnbittensor.org/subnets/metagraph)
— documentation built against **Bittensor Python SDK v10**; lite mode
(`lite=True`, the btcli subset) excludes weights and bonds, and the page
states ranks/trust also require `lite=False` for complete data. Every
field below must be re-verified against the installed version, because
docs and installed SDK can drift.

## 1. Field mapping: fixture JSON → SDK v10 (to verify)

Top level (fixture keys today: `block`, `data_label`, `netuid`, `network`,
`neurons`, `tempo`):

| Fixture field | SDK source (docs) | Type / unit to verify | Notes |
|---|---|---|---|
| `netuid` | `Metagraph(netuid=...)`, `meta.netuid` | int | Echo back the constructor argument; do not trust position |
| `network` | `meta.network` | str: `finney` (mainnet), `test`, local | Record verbatim in provenance |
| `block` | `meta.block` | tensor scalar → `.item()` int | Block at retrieval; all lag math depends on it |
| `tempo` | `meta.tempo` and `meta.hparams.tempo` | int, blocks per epoch (default ~360) | Verify both exist and agree; `tempo == 0` must stay `unknown` in staleness, never divide |
| `data_label` | ours, not SDK | str | Live snapshots get `LIVE - <network> netuid <n> block <b>`, never reuse the FIXTURE label |
| `neurons[]` | built by zipping per-neuron arrays (below) | list | Index `i` is a position, **not** the UID; always take `uid` from `meta.uids[i]` |

Provenance fields to add in live mode (not in fixture): `sdk_version`,
`python_version`, `fetched_at_utc`, `lite` (bool), `mechid`,
`mechanism_count`, and the emissions-split attribute — docs name it both
`mechanisms_emissions_split` (field list) and `meta.emissions_split`
(code example), so verify the real attribute name on the installed SDK
before coding against either.

Per neuron (fixture keys today: `active`, `emission`, `hotkey`,
`incentive`, `last_update`, `stake`, `trust`, `uid`, `validator_permit`,
`validator_trust`, `weights`):

| Fixture field | SDK source (docs) | Type / unit to verify | Risk / unknown handling |
|---|---|---|---|
| `uid` | `meta.uids[i]` | int | UIDs must be unique; diffing keys on UID, not index |
| `hotkey` | `meta.hotkeys[i]` | SS58 str | Public chain data; needed for hotkey-change diff |
| `stake` | `meta.S[i]` (aliases AS alpha / TS tao exist) | float stake weight (α + τ × 0.18 per docs) | Verify unit/scale; record which of S/AS/TS was used |
| `trust` | `meta.T[i]` | float ratio, 1.0 = perfect alignment | May be absent in lite mode → `unknown`, not 0 |
| `validator_trust` | `meta.Tv[i]` | float | Meaningful mainly for permit holders |
| `incentive` | `meta.I[i]` | float, normalized | Cross-snapshot floors assume ~0–1 scale; verify range |
| `emission` | `meta.E[i]` | docs: RAO (10^-9 TAO) per block | **Unit mismatch risk:** fixture emission values are arbitrary small floats. Label the live unit in provenance; never diff fixture vs live |
| `active` | `meta.active[i]` | bool, within `activity_cutoff` window | Verify dtype (numpy bool vs int) before JSON dump |
| `last_update` | `meta.last_update[i]` | int block number | Docs: last block neuron set weights. Verify semantics for non-validators — staleness alerts for miners may be misleading if they never set weights |
| `validator_permit` | `meta.validator_permit[i]` | bool | Permit count should be ≤ `hparams.max_validators` |
| `weights` | `meta.W[i]` row, full mode only | dense row, length should equal `n` | Fixture rows are shorter than the neuron count (4 weights, 5 neurons); live rows must be checked for shape `(n, n)`. On-chain weights are sparse and converted to dense by the SDK. Row-sum/normalization to verify. Commit-reveal subnets (`hparams.commit_reveal_weights_enabled`) may show committed-not-yet-revealed weights — record the flag |
| `bonds` | `meta.B[i]` row, full mode only | dense row | Not used by detectors yet; capture only if cheap, else omit as unknown |
| `coldkey`, `rank` (`meta.R`), `consensus` (`meta.C`), `dividends` (`meta.D`) | per docs | str / floats | In ARCHITECTURE data model but not in fixture; add only with tests, ranks may need `lite=False` |

Also verify: `meta.n` vs `meta.num_uids` vs `len(meta.uids)`,
`meta.version`, `meta.last_step`, `meta.blocks_since_last_step`,
`meta.hparams.activity_cutoff` (and whether an
`activity_cutoff_factor` supersedes it — staleness threshold should be
compared against the effective cutoff, not only `2 × tempo`), and whether
arrays are numpy or torch tensors (`.tolist()` / `.item()` handling must
work for both, and JSON serialization must not leak tensor types).

## 2. First read-only test — safe checklist

Preconditions (all must hold before running anything):

- [ ] Isolated venv; record `python --version` and, after install,
      `pip show bittensor` version. Pin the exact version that passes.
- [ ] No wallet present or created: the script must never import or
      instantiate a wallet, never prompt for a mnemonic/password, and
      contain no signing/extrinsic call. If the SDK prompts for wallet
      creation on import or sync, stop and record that as a finding.
- [ ] Start on `network="test"`, one small netuid, `lite=True` first,
      single sync, hard timeout. Only then one `lite=False` sync on the
      same netuid to compare fields. Mainnet (`finney`) read-only sync
      only after test passes, still one netuid, no polling loop.
- [ ] Respect public RPC rate limits: one sync per mode, cache the raw
      result, work from the cache afterwards. Note that SDK caching may
      write `~/.bittensor/metagraphs/.../*.pt` files — check what was
      written and do not commit cache files.
- [ ] Do not publish axon IPs/addresses (`meta.axons`, `meta.addresses`)
      in the recorded sample or demo; hotkeys/coldkeys are public chain
      data but keep the sample minimal.

Verification steps, in order:

1. [ ] Attribute inventory: dump `dir(meta)` and the type/shape/dtype of
       every attribute in the mapping tables, lite vs full. Diff against
       this plan; update the plan where reality differs.
2. [ ] Invariants on the normalized snapshot: array lengths all equal
       `n`; UIDs unique; `weights` shape `(n, n)` in full mode and
       absent/empty in lite mode; trust/incentive within observed range
       (record min/max, do not assume 0–1); `emission >= 0`;
       `last_update <= block`; permit count ≤ `max_validators`;
       `tempo > 0` or staleness reported `unknown`.
3. [ ] Lite vs full comparison at (nearly) the same block: which of
       trust/rank/weights/bonds actually disappear in lite mode, and do
       shared fields agree? This decides the honest `unknown` behavior.
4. [ ] Cross-check one lite snapshot against
       `btcli subnets metagraph --netuid <n> --network test --json-output`
       for the same subnet: UID count, a few hotkeys, stake ordering.
       Exact block equality is not required; note block numbers.
5. [ ] Run the existing analyzer on the normalized live snapshot, then
       on a second snapshot taken at least one tempo later, and confirm:
       no crash, `unknown` severities appear exactly where fields are
       missing, evidence blocks match snapshot blocks, and no alert
       language claims collusion (similarity evidence only).
6. [ ] Record evidence: normalized snapshot JSON (axon data stripped),
       provenance block (SDK/Python versions, network, netuid, mechid,
       lite/full, block, fetch time, SHA-256 of the file), console log,
       and the analyzer report. Only after this exists may README/demo
       wording change from "not yet tested" to a scoped live claim
       naming network, netuid, block, and SDK version.

Stop conditions: wallet/credential prompt, unexpected write/signing API
in the path, field shapes that contradict the mapping in ways that would
fabricate values, or RPC errors/rate-limit responses — in each case stop,
record the exact error, and keep fixture mode as the demo path. Never
fill a missing field with zero to make detectors run.

## 3. Adapter contract (what live ingest must guarantee)

- Pure normalization: SDK object in, fixture-shaped dict out; detectors
  unchanged. Missing attribute → key omitted or `None`, so existing
  `unknown` handling fires.
- `data_label` and provenance always set; fixture and live snapshots are
  never diffed against each other.
- Emission/stake units recorded in provenance; if units differ from
  fixture assumptions, thresholds/floors are re-checked before alerts
  are shown to anyone.
- One snapshot = one block: if sync spans blocks, the recorded `block`
  is the metagraph's own block field, not wall-clock fetch time.

## User clicks

None for this plan. For the live test itself: approve installing the
Bittensor SDK in an isolated venv and running one read-only test-network
sync (no account, wallet, or credential needed). HackQuest registration,
public repo, demo recording, and submission remain user clicks per
`SUBMISSION_CHECKLIST.md`. Winning is not guaranteed.
