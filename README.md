# Anitopia

Katalog dan rekomendasi anime berbasis data MyAnimeList. Dibuat untuk UAS TIH07 Pemrograman Web Framework (Python), semester ganjil 2026/2027. Co-founded by skuvis & txc.

Teknologi: FastAPI, Jinja2, CSS, JavaScript, scikit-learn (training), numpy (menjalankan model di server), PostgreSQL, Vercel + Supabase.

## Pemetaan soal

| Soal | Di mana |
|---|---|
| 1a. Preprocessing, training, testing | `ml/train_model.py` (split 80/20, `random_state=42`) |
| 1b. Evaluasi dengan metrik | Terminal saat training, `models/metrics.json`, bagian "Cara kerja model AI" di Home |
| 1c. Model disimpan untuk website | `models/recommender.joblib`, `models/score_predictor.joblib` (dipakai website), `models/sklearn/` (objek scikit-learn asli) |
| 2i. Website FastAPI, Jinja2, CSS, JS | `main.py`, `routers/`, `templates/`, `static/` |
| 2i-a. Home: tujuan, dataset, detail model AI | `/` |
| 2i-b. Contact Us | `/contact`, data anggota di `config.py` |
| 2ii. Database untuk hasil AI | `schema.sql`, tabel `recommendation_history` |
| 3a. Create | Form di `/predict` (POST `/predict`) |
| 3b. Read | Riwayat di `/predict` dan tombol "Lihat" |
| 3c. Delete | Tombol "Hapus" di riwayat (POST `/predict/hapus/{id}`), hanya muncul di browser yang membuat riwayat itu |
| 4. Laporan PDF | Disusun terpisah |

## Model AI

1. **Rekomendasi content-based.** Setiap anime diubah menjadi vektor TF-IDF (3.000 kata dan frasa) dari genre (bobot 3x), studio (2x), dan sinopsis. Input pengguna (60% anime favorit, 40% genre dan kata kunci suasana) dibandingkan dengan cosine similarity. Dari 30 anime teratas, 5 dipilih dengan Maximal Marginal Relevance (MMR, Carbonell dan Goldstein 1998, λ 0,7) supaya hasilnya tidak mirip satu sama lain, dengan satu judul per waralaba. Evaluasi: Precision@5 0,260, Hit rate@5 0,668, keragaman daftar (ILD) 0,896. Tanpa MMR: Precision@5 0,280, ILD 0,874. Pembanding: rekomendasi acak (P@5 0,108) dan rekomendasi anime terpopuler (0,127).
2. **Prediksi skor.** Ridge (baseline) dibandingkan dengan Random Forest (model utama) untuk memperkirakan skor MyAnimeList. Random Forest terpilih: MAE 0,341, RMSE 0,476, R² 0,585.

Kenapa server memakai numpy, bukan scikit-learn: paket scikit-learn dan SciPy sekitar 140 MB, sehingga bundle Vercel melewati batas 225 MB. Setelah training, parameter model (kosakata dan IDF TF-IDF, matriks katalog, komponen SVD, StandardScaler, pohon Random Forest) diekspor ke array numpy. `inferensi.py` menjalankannya dengan numpy, dan `train_model.py` memeriksa bahwa hasilnya sama dengan scikit-learn sebelum file disimpan.

## Dataset

`data/anime_dataset.csv` adalah [Kaggle Anime Dataset 2023](https://www.kaggle.com/datasets/dbdmobile/myanimelist-dataset) (24.905 baris, data MyAnimeList dari Jikan API). Setelah disaring tersisa 3.581 anime: tipe TV, Movie, ONA, dan OVA, rilis 1990 ke atas, minimal 25.000 anggota, tanpa konten dewasa.

Untuk memperbarui data sampai tahun ini, jalankan `ml/fetch_dataset.py` (lihat di bawah). "Trending hari ini" sudah mengambil data live dari Jikan saat website dibuka.

## Menjalankan di laptop (Windows)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

1. Di pgAdmin, buat database `db_anitopia`. Buka Query Tool di database itu, lalu jalankan isi `schema.sql`. Kalau tabelnya sudah ada dari versi sebelumnya, cukup jalankan ulang: kolom baru ditambahkan tanpa menghapus data.
2. Salin `.env.example` menjadi `.env`, lalu ganti `admin` dengan password PostgreSQL kamu.
3. Jalankan server, lalu buka http://127.0.0.1:8000

```
uvicorn main:app --reload
```

Status koneksi database bisa dicek di http://127.0.0.1:8000/api/health, dan dokumentasi API ada di `/docs`.

## Mencoba dari HP atau laptop teman

Klik dua kali `bagikan.bat` di folder project, lalu pilih:

1. **Wi-Fi yang sama:** script menampilkan alamat seperti `http://192.168.1.5:8000` untuk dibuka di HP teman. Saat jendela Windows Firewall muncul, centang Private networks lalu Allow.
2. **Link publik:** memakai Cloudflare Quick Tunnel (gratis, tanpa akun). Kalau `cloudflared` belum ada, script memasangnya lewat winget. Link `https://....trycloudflare.com` muncul di jendela dan berubah setiap kali dijalankan.

Selama dibagikan, website memakai database di laptop ini, jadi tutup dengan Ctrl+C setelah selesai. Siapa pun yang punya link bisa membuat riwayat, tapi riwayat hanya bisa dihapus dari browser yang membuatnya (cookie `anitopia_pemilik`, disimpan sebagai SHA-256 di kolom `owner_token`). Riwayat lama yang dibuat sebelum kolom itu ada dihapus lewat pgAdmin.

Saat link ditempel di WhatsApp atau Discord, muncul kartu preview dari tag Open Graph di `templates/base.html` dengan gambar `static/img/og-anitopia.jpg`. WhatsApp menyimpan preview cukup lama, jadi link yang sudah pernah dikirim mungkin masih memakai preview lama.

Tampilan mengikuti mode terang atau gelap di pengaturan HP dan laptop. Untuk mencobanya tanpa mengubah pengaturan: Chrome DevTools, menu tiga titik, More tools, Rendering, Emulate CSS prefers-color-scheme.

## Melatih ulang model

```
pip install -r requirements-ml.txt
python ml/train_model.py
```

Opsional, untuk mengambil data terbaru dari Jikan sebelum training (sekitar 4 menit untuk 5.000 anime):

```
python ml/fetch_dataset.py --halaman 200
python ml/train_model.py
```

Screenshot output terminal `train_model.py` dan isi `models/metrics.json` bisa dipakai untuk laporan.

## Uji otomatis

Butuh database lokal yang sudah jalan dan paket dari `requirements-ml.txt`. Script ini membuat lalu menghapus data uji sendiri.

```
python tests/uji_alur.py
```

## Mengekspor database (.sql) untuk dikumpulkan

Di pgAdmin: klik kanan database `db_anitopia`, pilih Backup, isi nama file `db_anitopia.sql`, Format Plain, lalu di tab Data Options centang Owner pada "Do not save". Atau lewat terminal, memakai pg_dump yang versinya sama dengan server (contoh untuk PostgreSQL 19):

```
"C:\Program Files\PostgreSQL\19\bin\pg_dump.exe" -U postgres -d db_anitopia --no-owner --no-privileges -f db_anitopia.sql
```

Kalau muncul `server version mismatch`, pgAdmin memakai pg_dump versi lama. Ubah di File, Preferences, Paths, Binary paths: isi baris PostgreSQL 19 dengan `C:\Program Files\PostgreSQL\19\bin` dan centang Set as default.

## Deploy ke Vercel + Supabase

1. Push folder ini ke repository GitHub. `.vercelignore` membuat dataset mentah, folder `ml/`, `tests/`, dan `models/sklearn/` tidak ikut diunggah.
2. Di Supabase, buat project dengan region Southeast Asia (Singapore) dan catat database password-nya. Buka SQL Editor, tempel isi `schema.sql`, lalu Run.
3. Klik tombol Connect di bagian atas dashboard, lalu salin URI di bagian **Transaction pooler** (port 6543, alamatnya `...pooler.supabase.com`). Ganti `[YOUR-PASSWORD]` dengan database password. Jangan pakai Direct connection: di paket gratis alamat itu hanya IPv6, sedangkan pooler bisa diakses lewat IPv4. Kalau password berisi karakter seperti `@ # / ? %`, ganti password-nya di Settings, Database dengan huruf dan angka saja, supaya URI tidak rusak.
4. Di Vercel, import repository tersebut. Framework Preset FastAPI, setting lain biarkan bawaan. Tambahkan Environment Variable `DATABASE_URL` berisi URI tadi, lalu Deploy.
5. Di Settings, Functions, ubah Function Region ke Singapore (sin1), lalu Redeploy.
6. Buka `/api/health` di alamat Vercel. Kalau database tertulis terhubung, semuanya sudah jalan.

`schema.sql` juga menyalakan Row Level Security di tabel riwayat. Supabase membuka tabel di schema public lewat Data API, dan tabel yang dibuat dari SQL Editor belum dilindungi RLS. Dengan RLS menyala dan tanpa policy, tabel tidak bisa dibaca lewat API publik Supabase, sedangkan website tetap bisa karena terhubung sebagai pemilik tabel.

Catatan: jangan tambahkan file `.python-version` berisi 3.14. Vercel CLI versi sekarang tetap memasang Python 3.12 dan build-nya gagal karena versi tidak cocok. Tanpa file itu, Vercel memakai Python 3.12, dan semua paket di `requirements.txt` sudah diuji di versi tersebut.

## Data anggota dan foto

- Nama, NIM, dan tautan diisi di `config.py`. Baris yang dikosongkan tidak ditampilkan.
- Foto diletakkan di `static/img/founders/skuvis.jpg` dan `static/img/founders/txc.jpg`.

## Struktur

```
main.py              aplikasi FastAPI (entrypoint lokal dan Vercel)
config.py            path, DATABASE_URL, data anggota
database.py          koneksi psycopg2 dan query riwayat
ai.py                memuat model dan membuat rekomendasi
inferensi.py         TF-IDF, cosine similarity, MMR, dan Random Forest versi numpy
fitur.py             aturan fitur yang sama untuk training dan website
katalog.py           filter katalog, trending Jikan, tautan tonton
routers/halaman.py   Home, Katalog, Rekomendasi (Create, Read, Delete), Contact Us
routers/api.py       /api/anime, /api/anime/{id}, /api/trending, /api/health
ml/                  fetch_dataset.py, train_model.py
data/                anime_dataset.csv (mentah), katalog.json (hasil preprocessing)
models/              model .joblib, metrics.json, dataset_stats.json
templates/, static/  tampilan
schema.sql           struktur tabel PostgreSQL
tests/uji_alur.py    uji alur dari ujung ke ujung
```

## Sumber dan lisensi

- Data anime dari MyAnimeList, lewat Kaggle Anime Dataset 2023 (dbdmobile) dan [Jikan API](https://jikan.moe). Poster milik pemegang hak masing-masing.
- Font Dela Gothic One dan Overpass, lisensi SIL Open Font License (`static/fonts/LISENSI-FONT.txt`).
- Chart.js, lisensi MIT.
