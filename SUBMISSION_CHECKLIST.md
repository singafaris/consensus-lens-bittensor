# Submission Checklist — 2026 Bittensor Global Hackathon

Deadline: **12 Jan 2027 23:59 UTC+8 = 22:59 WIB** (roster lock = submission deadline).
Track: Developer Tools & Infrastructure ($3,000 pool).
HackQuest account verified + registered + draft saved (per tracker 13 Dec 2026); final submission not yet sent.

## User clicks (only the user can do these)

- [x] Register on HackQuest and join the hackathon (one team, one project; team size 1–5)
- [ ] Confirm eligibility details on the platform (18+, local laws/sanctions)
- [x] Create the public GitHub repo and push — https://github.com/singafaris/consensus-lens-bittensor (public, 15 Dec 2026, 31 tests OK)
- [ ] Record/upload the demo video and verify the link logged-out
- [ ] Submit the project form before the deadline and save proof of submission
- [ ] If we win: complete KYC/sanctions verification under real name, confirm the USDC payout chain with organizers (not stated on the official page), and provide a valid wallet address for that chain only after confirming it

## Agent preparation

- [x] Prepare live verification plan: fixture→SDK v10 field mapping, lite vs full unknowns, first read-only test checklist (`docs/LIVE_VERIFICATION_PLAN.md`) — plan only, no live query run yet
- [ ] Verify Bittensor SDK version + field mapping with one real read-only metagraph snapshot; record the sample and pin versions (needs user approval to install SDK in isolated venv + one test-network sync; no account/wallet/credential)
- [x] Implement snapshot diffing across time (fixture mode: metric/incentive deltas, permit changes, weight-copy persistence, Markdown/JSON reports)
- [x] Threshold config file for detectors/watchlist netuids (`--config` JSON, strict validation, defaults unchanged, thresholds echoed in reports; `config.example.json`; 31 tests total)
- [ ] Finalize README (setup, architecture, honest limitations, pre-existing work disclosure: airdrop-agent and Long Tail MVP are prior work; Consensus Lens code is new)
- [x] Write the short pitch / GTM summary (`PITCH.md`, 13 Dec 2026)
- [x] Final check (13 Dec 2026 rotation): secret scan clean, no wallet files, fixture labeled, 31 tests OK from this clean package copy

## Unconfirmed items to verify before submitting

- [ ] Per-place prize split inside the $3,000 Tools pool (official page shows pool totals; a third-party write-up claims $1,500/$1,000 + five $100 community prizes — treat as unconfirmed until seen on HackQuest)
- [ ] Track-specific judging criteria (page notes a separate Judging page per track)
- [ ] USDC payout chain and wallet format expected
- [ ] Whether demo video has a duration/format limit on the submission form
- [ ] KYC documents accepted for Indonesia

## Boundaries

- Read-only tool: no wallet connection, signing, staking, or weight-setting, ever, in this project.
- No claim of live integration until a real snapshot run is recorded.
- Winning is not guaranteed; this is a competitive $3,000-pool track.
