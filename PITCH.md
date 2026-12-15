# Consensus Lens — Pitch singkat

**Track:** Developer Tools & Infrastructure, 2026 Bittensor Global Hackathon (HackQuest)
**Deadline submit:** 12 Jan 2027 22.59 WIB

Subnet owner dan validator butuh bukti, bukan skor kotak hitam. Consensus Lens
membandingkan snapshot metagraph dari waktu ke waktu dan menandai anomali
konsensus — kemiripan weight-copy antar-validator, neuron stale, outlier
trust/incentive — lengkap dengan angka before/after dan rentang block supaya
temuan bisa direproduksi dari data chain.

- Read-only penuh: tanpa wallet, tanpa signing, tanpa stake, tanpa dana berisiko.
- Data hilang dilaporkan `unknown`, tidak pernah dibaca sebagai nol.
- Fixture selalu dilabeli fixture; klaim live hanya setelah snapshot asli direkam.
- Teruji lokal: 31 tests OK (fixture sintetis berlabel, diverifikasi ulang 13 Des 2026).

**Status jujur:** prototipe fixture; integrasi subnet live belum teruji.
Akun HackQuest terverifikasi, terdaftar hackathon, proyek solo Consensus Lens
dibuat, draft submission tersimpan. Sisa sebelum submit: repo publik ini,
demo video, wallet address (hanya setelah chain payout dikonfirmasi),
submit final.

**Prior work disclosure:** airdrop-agent dan Long Tail CoinGecko agent adalah
karya sebelumnya dari builder yang sama; kode Consensus Lens ditulis baru
untuk hackathon ini.

Pool track Developer Tools $3.000; split per juara dan chain USDC payout
belum terkonfirmasi resmi — tidak diasumsikan di pitch ini. Kemenangan
tidak dijamin; ini track kompetitif.
