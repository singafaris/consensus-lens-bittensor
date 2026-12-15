# Demo Plan — Consensus Lens (≤3 minutes)

Official requirement: demo video or live product walkthrough showing core
functionality. No duration limit is stated on the hackathon page; keep it
under 3 minutes anyway.

## Script outline

1. **Problem (20s).** Subnet owners see emissions and rankings, but
   consensus anomalies — copied weights, silent validators, sudden trust
   shifts — hide inside the metagraph. Dashboards show state; nobody
   shows the diff with evidence.
2. **Fixture run (40s).** Run the analyzer on the labeled synthetic
   snapshot: one weight-copy pair flagged with similarity value, one
   stale permit holder, one trust outlier. Then run the diff mode
   (`--previous fixtures/sample_snapshot.json` on the second fixture):
   incentive spike 0.42 → 0.85, permit lost/gained, weight-copy
   persistence across both snapshots, top movers. Point at the evidence
   fields (blocks, UIDs, before/after, threshold) and the JSON format
   option for machine consumption.
3. **Live snapshot (60s, only if verified by then).** Sync one real
   subnet metagraph read-only, run the same detectors, show the report.
   If live mode is not verified, say so on camera and stay in fixture
   mode — never fake a live run.
4. **Honesty features (30s).** Show lite-mode snapshot disabling the
   weight-copy detector with an explicit `unknown` note instead of
   inventing weights.
5. **Close (30s).** Read-only by construction, open source, roadmap:
   multi-netuid watchlist + alerts. Built during the hackathon;
   pre-existing related work (airdrop-agent, Long Tail agent) disclosed.

## Recording checklist

- [ ] Terminal font large, secrets/wallet files nowhere on screen
- [ ] Fixture data labeled verbally and on screen
- [ ] Commands copy-pasteable from README quickstart
- [ ] Upload, then verify the link logged-out
