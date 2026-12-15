# Demo Recording Pack — Consensus Lens (≤3 minutes)

Paket rekam siap pakai untuk demo video / live walkthrough 2026 Bittensor
Global Hackathon (track Developer Tools & Infrastructure). Tidak ada akun,
registrasi, atau submit yang dibuat untuk paket ini.

**Status jujur saat paket ini ditulis (11 Des 2026):**

- Fixture mode teruji: **31 tests OK**
  (`python3 -m unittest discover -s tests -v` → `Ran 31 tests ... OK`).
- Demo fixture terverifikasi: snapshot tunggal = **3 alerts**
  (high=2, medium=1); mode diff dua snapshot = **8 alerts**
  (high=4, medium=4).
- **Live subnet integration BELUM teruji.** Belum ada sync metagraph asli,
  SDK belum terpasang, field SDK belum diverifikasi terhadap versi
  terpasang. Video versi sekarang adalah **fixture-only** dan harus
  mengatakannya terang-terangan di kamera.
- Deadline submit: **12 Jan 2027 22:59 WIB**.

Aturan emas: fixture tidak pernah disajikan seolah live, alert tidak
pernah disajikan sebagai vonis kecurangan, dan angka yang belum
terverifikasi tidak pernah diucapkan sebagai fakta.

---

## 1. Persiapan 10 menit sebelum rekam

1. Buka terminal bersih di folder repo, font besar (minimal 16–18pt),
   tema kontras tinggi. Jalankan sekali untuk memastikan tidak error:

   ```bash
   cd ~/workspace/bittensor-hackathon
   python3 -m unittest discover -s tests
   python3 -m src.analyzer fixtures/sample_snapshot.json
   python3 -m src.analyzer fixtures/sample_snapshot_next.json \
     --previous fixtures/sample_snapshot.json
   ```

   Hasil yang harus terlihat: `Ran 31 tests ... OK`, lalu 3 alerts,
   lalu 8 alerts. Kalau beda, berhenti dan perbaiki dulu — jangan rekam
   di atas hasil yang tidak cocok dengan narasi.

2. Siapkan hanya dua jendela: terminal (utama) dan, opsional, README
   repo di browser/editor untuk segmen penutup. Tutup semua jendela lain.
3. Matikan notifikasi (Do Not Disturb), tutup aplikasi chat/email,
   sembunyikan bookmark bar dan tab lain.
4. Bersihkan riwayat terminal yang terlihat (`clear`), pastikan prompt
   tidak menampilkan path/email/username yang tidak perlu.
5. Siapkan perintah sebagai teks yang bisa di-paste, urut sesuai rundown
   di bawah, supaya tidak ada typo di kamera.
6. Tes mikrofon 10 detik, dengarkan ulang. Rekam di ruangan senyap.
7. Latihan sekali penuh dengan timer. Target selesai **2:40–2:55**;
   kalau lewat 3:00, potong segmen config (2:15–2:35), bukan segmen
   kejujuran fixture.

## 2. Rundown menit-per-menit + layar + aksi

| Waktu | Layar yang tampil | Aksi di kamera | Poin yang harus terdengar |
|---|---|---|---|
| 0:00–0:25 | Terminal kosong, judul repo/README sekilas (opsional) | Tidak mengetik dulu; bicara ke kamera/voice-over | Masalah: dashboard menunjukkan state, bukan diff; anomali konsensus tersembunyi di metagraph |
| 0:25–0:45 | Terminal | Paste perintah snapshot tunggal, Enter | Ini **fixture sintetis berlabel**, bukan subnet asli; live belum teruji |
| 0:45–1:15 | Output 3 alerts | Scroll/highlight perlahan: weight-copy UID 0–1 similarity 1.0000, staleness UID 2 lag 2000 blok, trust outlier UID 3 | Tiap alert bawa bukti: blok, UID, nilai, threshold; similarity = bukti, bukan vonis |
| 1:15–1:30 | Terminal | Paste perintah diff `--previous`, Enter | Snapshot kedua, 720 blok kemudian; ini inti produknya: diff antar waktu |
| 1:30–2:15 | Output diff report 8 alerts + top movers | Highlight: incentive UID 3 0.42 → 0.85, permit lost UID 2 / gained UID 4, weight-copy persistence, baris Thresholds | Before/after + threshold tercetak di laporan; hasil bisa direproduksi dari data yang sama |
| 2:15–2:35 | Terminal | `python3 -m src.analyzer --show-default-config` (atau sebutkan JSON format) | Threshold transparan dan bisa dikonfigurasi; nilai hilang dilaporkan `unknown`, tidak dibaca nol |
| 2:35–2:55 | Terminal hasil test / README | `python3 -m unittest discover -s tests` → 31 tests OK; tutup dengan roadmap | Read-only: tanpa wallet/signing/dana; roadmap watchlist multi-netuid + alert; dibangun selama hackathon, karya terkait sebelumnya didisclose |

Perintah persis yang di-paste (sudah terverifikasi jalan):

```bash
python3 -m src.analyzer fixtures/sample_snapshot.json
python3 -m src.analyzer fixtures/sample_snapshot_next.json \
  --previous fixtures/sample_snapshot.json
python3 -m src.analyzer --show-default-config
python3 -m unittest discover -s tests
```

Opsional kalau waktu longgar (ganti segmen config, jangan menambah
durasi): tampilkan `--format json` pada perintah diff untuk menunjukkan
output machine-readable.

## 3. Narasi siap baca (Bahasa Inggris, ±400 kata ≈ 2:40–2:55)

Baca apa adanya; jangan menambah klaim live, klaim akurasi deteksi di
subnet asli, atau janji hadiah. Kalimat fixture/live di segmen 0:25
wajib diucapkan.

> **[0:00]** "Subnet owners can see emissions and rankings, but
> consensus anomalies hide inside the metagraph: copied weights, silent
> validators, sudden trust shifts. Dashboards show state. Nobody shows
> the diff, with evidence. Consensus Lens does exactly that.
>
> **[0:25]** What you are about to see runs on clearly labeled synthetic
> fixture data, not a real subnet. Live metagraph integration is not
> tested yet, and I will not fake it. The detectors, the diffing, and
> the reporting are real and tested.
>
> **[0:45]** On a single snapshot, Consensus Lens flags three things.
> Validators UID 0 and UID 1 have near-identical weight vectors, cosine
> similarity 1.0 against a 0.98 threshold. UID 2 holds a validator
> permit but has not updated for 2,000 blocks, far beyond two tempos.
> And UID 3 earns incentive while its trust sits below the floor.
> Every alert carries its evidence: block, UIDs, values, and the
> threshold that fired. Similarity is evidence, not a verdict —
> legitimate convergence is possible, and the report says so.
>
> **[1:15]** The real product is the diff. Here is the same subnet 720
> blocks later. Incentive for UID 3 jumps from 0.42 to 0.85. UID 2
> loses its validator permit, UID 4 gains one. And the weight-copy pair
> is still near-identical in both snapshots — persistence across time
> is a much stronger signal than a single snapshot. Top movers,
> before-and-after values, and the exact thresholds are printed in
> every report, in Markdown or JSON, so any subnet owner can reproduce
> the result from the same data.
>
> **[2:15]** Thresholds are transparent config, validated strictly —
> a bad value is a hard error, never silently clamped. And missing
> data is reported as unknown, never read as zero. If weights are
> absent, the weight-copy detector says unknown instead of inventing
> numbers.
>
> **[2:35]** Consensus Lens is read-only by construction: no wallet, no
> signing, no funds at risk. Thirty-one unit tests pass on the fixture
> suite. Next steps are verified live metagraph sync, a multi-netuid
> watchlist, and alerts. This was built during the hackathon; my
> related prior work is disclosed in the submission. Thank you."

Catatan pengucapan: "metagraph" = ME-ta-graf, "UID" dibaca per huruf
"U-I-D", angka desimal dibaca "zero point four two".

### Varian segmen live (HANYA kalau live sudah terverifikasi)

Jangan pakai varian ini sebelum checklist di
`docs/LIVE_VERIFICATION_PLAN.md` selesai dan ada snapshot live nyata
dengan provenance (versi SDK, netuid, blok) yang bisa ditampilkan.
Kalau sudah terverifikasi, ganti kalimat fixture di 0:25 dengan:

> "This run uses a real read-only metagraph snapshot of netuid
> [SEBUTKAN], synced at block [SEBUTKAN] with SDK version [SEBUTKAN].
> No wallet, no signing — read-only only."

…lalu sebutkan alert live apa adanya, termasuk kalau hasilnya nol
alert. Nol alert di subnet sehat adalah hasil yang jujur dan tetap
mendemo-kan produknya; jangan mengarang alert.

## 4. Larangan tampil (cek sebelum dan sesudah rekam)

Tidak boleh terlihat di frame, walau sekilas:

- Seed phrase, mnemonic, private key, password, OTP, API key/token
  apa pun — Consensus Lens tidak membutuhkannya; kalau ada di layar,
  itu dari jendela lain yang lupa ditutup.
- Wallet address pribadi, saldo wallet, riwayat transaksi pribadi.
- Email, nomor telepon, notifikasi chat, nama file pribadi, riwayat
  terminal di luar perintah demo.
- Tab browser berisi akun HackQuest/GitHub yang sudah login dengan
  data pribadi, halaman KYC, atau dokumen identitas.
- Fixture disajikan seolah data live, laporan lama disajikan seolah
  hasil run baru, atau alert fixture disebut sebagai temuan di subnet
  asli mana pun.
- Klaim lisan yang dilarang: "terbukti mendeteksi kecurangan di subnet
  asli", akurasi/presisi deteksi, jumlah pengguna, dukungan/afiliasi
  resmi Bittensor Foundation/Federation, chain payout USDC (belum
  dinyatakan resmi), dan janji menang hadiah.

Kalau rahasia apa pun sempat tampil di video yang sudah terupload:
hapus video, lalu **rotate/ganti rahasia itu** — mengedit video saja
tidak cukup karena salinan bisa sudah terunduh.

## 5. Setelah rekam: upload dan verifikasi

1. Tonton ulang video penuh sekali: audio jelas, teks terminal terbaca,
   label FIXTURE terlihat di output, tidak ada larangan tampil yang
   bocor, durasi ≤3:00.
2. Upload ke YouTube (unlisted/public sesuai aturan submit) atau Loom.
   Judul contoh: `Consensus Lens — Bittensor Consensus Anomaly Monitor
   (fixture demo)`. Deskripsi cantumkan: fixture sintetis berlabel,
   live belum teruji, link repo publik setelah ada.
3. Buka link video dalam mode logged-out/incognito; pastikan bisa
   diputar tanpa login. Lakukan yang sama untuk link repo.
4. Simpan link video + repo untuk form submit, screenshot halaman
   konfirmasi setelah submit, lalu klik ulang kedua link dari
   submission untuk memastikan tidak salah tempel.
5. Kalau live terverifikasi setelah video fixture dibuat dan waktu
   masih cukup sebelum 12 Jan 2027 22:59 WIB, rekam ulang dengan
   varian segmen live; kalau tidak, video fixture jujur ini yang
   disubmit.

## 6. Klik user yang masih dibutuhkan

Paket ini hanya persiapan rekaman. Yang tetap harus dilakukan user
sendiri:

1. Setujui/tolak uji live: install SDK Bittensor di venv terisolasi +
   satu sync read-only ke test network (tanpa akun/wallet/kredensial),
   sesuai `docs/LIVE_VERIFICATION_PLAN.md`.
2. Registrasi HackQuest + join hackathon, baca rules penuh.
3. Buat repo GitHub publik, push, verifikasi logged-out.
4. Rekam demo mengikuti rundown ini, upload, verifikasi link
   logged-out.
5. Submit sebelum **12 Jan 2027 22:59 WIB**; kalau menang, KYC atas
   nama asli dan konfirmasi chain USDC ke organizer sebelum memberi
   wallet address apa pun.

Menang tidak dijanjikan — track Developer Tools pool-nya $3.000 dan
kompetitif; yang siap sekarang adalah demo fixture yang jujur,
teruji 31 tests, dan tinggal direkam.
