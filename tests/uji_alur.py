"""Uji alur Anitopia dari ujung ke ujung (butuh PostgreSQL sesuai DATABASE_URL).

Jalankan dari folder project:  python tests/uji_alur.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import ai  # noqa: E402
import inferensi  # noqa: E402
from fitur import inti_judul, tier, waralaba_sama  # noqa: E402
from main import app  # noqa: E402

c = TestClient(app)
lulus = 0


def cek(kondisi, pesan):
    global lulus
    assert kondisi, pesan
    lulus += 1


# Aturan fitur
cek(inti_judul("Shingeki no Kyojin Season 3 Part 2") == "shingeki no kyojin", "inti judul season")
cek(waralaba_sama("naruto", "the last", "the last naruto the movie"), "movie satu waralaba")
cek(not waralaba_sama("one", "one punch man", "one punch man"), "inti pendek tidak dicocokkan sebagian")
cek([tier(8.6), tier(8.0), tier(7.5), tier(7.4)] == ["Masterpiece", "Must Watch", "Great", "Recommended"], "tier")

# Halaman utama
for url in ["/", "/catalog", "/predict", "/contact", "/docs"]:
    r = c.get(url)
    cek(r.status_code == 200, f"{url} -> {r.status_code}")
home = c.get("/").text
cek("Populer pada masanya" in home and "Cara kerja model AI" in home and "Dataset" in home, "isi home")
cek("Co-founded by" in home and "skuvis" in home and "txc" in home, "footer pendiri")
cek("Full-stack developer" in c.get("/contact").text, "peran di contact")

# API katalog
r = c.get("/api/anime", params={"genre": ["Action", "Fantasy"], "urut": "skor", "per": 5}).json()
cek(r["total"] > 0 and all({"Action", "Fantasy"} <= set(ai.anime(a["id"])["genre"]) for a in r["data"]), "filter genre")
skor = [a["skor"] or 0 for a in r["data"]]
cek(skor == sorted(skor, reverse=True), "urut skor")
cek(c.get("/api/anime", params={"era": "1990s", "per": 60}).json()["data"][0]["era"] == "1990s", "filter era")
cek(c.get("/api/anime", params={"q": "mappa"}).json()["total"] > 5, "cari studio")
d = c.get(f"/api/anime/{ai.cari_judul('Death Note')['id']}").json()
cek(len(d["mirip"]) == 6 and len(d["tonton"]) == 5 and d["skor_ai"] > 5, "detail anime")
cek(c.get("/api/anime/999999999").status_code == 404, "detail 404")
cek(c.get("/api/trending").json()["sumber"] in ("live", "cadangan"), "trending")
cek(c.get("/api/health").json()["database"]["status"] == "terhubung", "health database")

# Validasi form
r = c.post("/predict", data={"nama": "", "era": "All"})
cek(r.status_code == 400 and "Isi nama dulu" in r.text and "Isi minimal satu" in r.text, "validasi kosong")
r = c.post("/predict", data={"nama": "Uji", "favorit": "Judul Ngawur Sekali", "era": "All"})
cek(r.status_code == 400 and "tidak ditemukan di katalog" in r.text, "validasi judul")
r = c.post("/predict", data={"nama": "Uji", "favorit": "Naruto, Bleach, Death Note, Monster", "era": "All"})
cek(r.status_code == 400 and "maksimal 3" in r.text, "validasi jumlah favorit")
fav, hilang = ai.cari_favorit("Violet Evergarden, Frieren")
cek([a["judul"] for a in fav] == ["Violet Evergarden", "Sousou no Frieren"] and not hilang, "favorit ganda dan longgar")
r = c.post("/predict", data={"nama": "Uji", "genre": ["Action", "Drama", "Comedy", "Romance", "Sports"]})
cek(r.status_code == 400 and "paling banyak 4" in r.text, "validasi genre")
r = c.post("/predict", data={"nama": "Uji", "genre": ["Action"], "era": "1980s"})
cek(r.status_code == 400 and "era tidak dikenal" in r.text, "validasi era")
r = c.post("/predict", data={"nama": "<script>alert(1)</script>", "genre": ["Action"]}, follow_redirects=False)
rid_xss = int(re.search(r"hasil=(\d+)", r.headers["location"]).group(1))
cek("<script>alert(1)</script>" not in c.get("/predict").text, "nama di-escape")

# CREATE
r = c.post("/predict", data={"nama": "Wong Jowo", "favorit": "Sousou no Frieren", "genre": ["Adventure", "Fantasy"],
                             "suasana": "journey after the hero defeated the demon king", "era": "All"},
           follow_redirects=False)
cek(r.status_code == 303, "create redirect")
rid = int(re.search(r"hasil=(\d+)", r.headers["location"]).group(1))

# READ
halaman = c.get(r.headers["location"]).text
cek("Untuk Wong Jowo" in halaman and f"Riwayat #{rid}" in halaman and "Cocok" in halaman, "read hasil")
cek(halaman.count('class="butir"') == 5, "5 rekomendasi")
cek("Sousou no Frieren" in halaman, "riwayat memuat favorit")
r = c.post("/predict", data={"nama": "Dua favorit", "favorit": "Violet Evergarden, Frieren",
                             "genre": ["Drama", "Adventure", "Slice of Life"]}, follow_redirects=True)
rid_dua = int(re.search(r"Riwayat #(\d+)", r.text).group(1))
cek("Violet Evergarden, Sousou no Frieren" in r.text and r.text.count('class="butir"') == 5, "rekomendasi dua favorit")
cek("Violet Evergarden</button>" not in r.text, "favorit sendiri tidak direkomendasikan")
r = c.post("/predict", data={"nama": "Era", "genre": ["Romance"], "era": "2000s"}, follow_redirects=True)
rid_era = int(re.search(r"Riwayat #(\d+)", r.text).group(1))
cek(r.text.count('class="titik" data-era="2000s"') >= 5, "filter era dihormati")

# Rekomendasi beragam (MMR)
rel, sim = np.array([1.0, 0.9, 0.6]), np.array([[1, 1, 0], [1, 1, 0], [0, 0, 1.0]])
cek(inferensi.mmr(rel, sim, 2, 1.0) == [0, 1] and inferensi.mmr(rel, sim, 2, 0.7) == [0, 2], "MMR hindari kembar")
hasil = ai.rekomendasi([ai.cari_judul("Naruto")])
cek(len({inti_judul(a["judul"]) for a in hasil}) == 5, "5 waralaba berbeda")
cek([a["cosine"] for a in hasil] == sorted((a["cosine"] for a in hasil), reverse=True), "urut dari paling mirip")

# DELETE hanya dari browser pembuat
r = c.post("/predict", data={"nama": "Cookie", "genre": ["Action"]}, follow_redirects=False)
kue = r.headers["set-cookie"].lower()
cek("httponly" in kue and "samesite=lax" in kue, "cookie pemilik HttpOnly dan SameSite")
rid_kue = int(re.search(r"hasil=(\d+)", r.headers["location"]).group(1))
tamu = TestClient(app)
r = tamu.post(f"/predict/hapus/{rid_kue}", follow_redirects=False)
cek("pesan=bukan" in r.headers["location"], "hapus dari browser lain ditolak")
halaman_tamu = tamu.get("/predict").text
cek(f"#{rid_kue}</td>" in halaman_tamu and f'data-hapus="{rid_kue}"' not in halaman_tamu, "tamu tidak melihat Hapus")
cek(f'data-hapus="{rid_kue}"' in c.get("/predict").text, "pembuat melihat Hapus")

# DELETE
for x in (rid, rid_era, rid_xss, rid_dua, rid_kue):
    r = c.post(f"/predict/hapus/{x}", follow_redirects=False)
    cek(r.status_code == 303 and "pesan=hapus" in r.headers["location"], "delete redirect")
cek(f"#{rid}</td>" not in c.get("/predict").text, "baris terhapus")
cek("pesan=hilang" in c.post(f"/predict/hapus/{rid}", follow_redirects=False).headers["location"], "hapus dua kali")

print(f"Semua lulus: {lulus} pemeriksaan")
