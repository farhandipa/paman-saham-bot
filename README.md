# PAMAN SAHAM | News Catalyst Alert

Bot gratis yang mengirim berita **katalis positif** saham BEI ke Discord **tiap 10 menit, 09:30–17:00 WITA**, hari bursa saja.

Alur setiap run:
1. Ambil berita terbaru dari RSS (CNBC Indonesia, Antara, dan Google News yang mencakup Kontan, Bisnis, Emitennews, IDX Channel, dll.).
2. Buang berita yang sudah pernah dinilai dan yang bukan berita saham.
3. AI (Gemini free tier) membaca tiap berita: emiten, kategori, sentimen, impact, Catalyst Score 0–100, horizon, status.
4. Hanya berita **POSITIVE** dengan skor ≥ 50 yang dikirim, maksimal 25 per run, urut skor tertinggi.
5. Konfirmasi pasar dari Yahoo Finance: volume, volume spike, net volume, ADX, reaksi harga.

## Yang perlu disiapkan (semua gratis)

| Kebutuhan | Cara mendapatkan |
|---|---|
| Discord Webhook URL | Discord → Edit Channel → Integrations → Webhooks → New Webhook → Copy URL |
| Gemini API key | https://aistudio.google.com/apikey → Create API key |
| Repo GitHub **publik** | Upload isi folder ini ke repo baru |
| Akun cron-job.org | https://cron-job.org (pemicu tepat waktu tiap 10 menit) |

## Pemasangan

1. **Repo GitHub:** buat repo publik, upload semua file folder ini.
2. **Secrets:** repo → Settings → Secrets and variables → Actions → New repository secret:
   - `DISCORD_WEBHOOK_URL`
   - `GEMINI_API_KEY`
3. **Tes:** tab Actions → *Paman Saham News* → Run workflow → centang *force* → Run. Cek channel Discord.
4. **Pemicu tiap 10 menit (cron-job.org):**
   - Buat GitHub token: Settings → Developer settings → Fine-grained tokens → akses hanya ke repo ini, permission **Actions: Read and write**.
   - Di cron-job.org buat cronjob:
     - URL: `https://api.github.com/repos/<USER>/<REPO>/actions/workflows/news.yml/dispatches`
     - Method: POST, Body: `{"ref":"main"}`
     - Header: `Authorization: Bearer <TOKEN>`, `Accept: application/vnd.github+json`
     - Jadwal: tiap 10 menit, Senin–Jumat, zona waktu Asia/Makassar.
   - Bot sendiri tetap mengecek jam 09:30–17:00 WITA dan hari libur, jadi pemicu di luar jam aman.

Jadwal bawaan GitHub (`schedule` di workflow) tetap aktif sebagai cadangan. Berita tidak akan terkirim dua kali.

## Pengaturan (opsional)

Bisa diatur lewat Settings → Variables (atau env di workflow):

| Variabel | Bawaan | Arti |
|---|---|---|
| `START_TIME_WITA` / `END_TIME_WITA` | 09:30 / 17:00 | Jendela kirim |
| `MAX_NEWS_PER_RUN` | 25 | Maksimal berita per run |
| `MIN_SCORE` | 50 | Skor minimum untuk dikirim |
| `JUMBO_MIN_IDR` | 1e12 | Nilai minimum (Rupiah) agar aksi korporasi/akuisisi/proyek/ekspansi ditandai 🚨 JUMBO dan selalu dikirim |
| `USD_IDR` | 16500 | Kurs untuk mengonversi nilai transaksi dalam dolar |
| `GEMINI_MODEL` | gemini-3.5-flash-lite | Ganti bila Google mengganti nama model |
| `EXTRA_RSS_FEEDS` | – | Tambah sumber: `Nama|url;Nama2|url2` |

- `data/holidays.json`: tanggal libur bursa. Perbarui tiap tahun dari idx.co.id.
- `data/indices.json`: konstituen indeks (LQ45, IDX30, JII, dll.). Bila diisi, nama indeks muncul di pesan.

## Tes lokal

```bash
pip install -r requirements.txt
python -m bot.main --force --dry-run     # cetak ke layar, tidak kirim ke Discord
```

## Batasan

- Jumlah berita positif baru per 10 menit bergantung pada pasar; bisa 0 di jam sepi.
- Kuota Gemini gratis terbatas per menit dan per hari. Bot membatasi diri (8 berita per panggilan, maks 6 panggilan per run). Bila kuota habis, sisa berita dinilai di run berikutnya.
- Data pasar Yahoo Finance bisa tertunda sekitar 10–15 menit. Kiriman 09:30 WITA (sebelum pasar buka) memakai data hari bursa sebelumnya.
- Bukan rekomendasi investasi.
