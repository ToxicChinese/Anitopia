"""Perbarui data/anime_dataset.csv dengan data terbaru dari Jikan API (MyAnimeList).

Dataset awal di repo adalah Kaggle Anime Dataset 2023, jadi anime 2024 ke atas belum lengkap.
Script ini mengambil anime terpopuler dari Jikan, lalu menggabungkannya ke CSV yang ada
(baris dengan anime_id sama diganti data terbaru). Kolomnya sama dengan format Kaggle,
jadi ml/train_model.py tidak perlu diubah.

Jalankan dari folder project, lalu latih ulang:
    python ml/fetch_dataset.py --halaman 200
    python ml/train_model.py

Jikan membatasi 3 permintaan per detik dan 60 per menit, jadi 200 halaman (5.000 anime)
butuh sekitar 4 menit. Kalau Jikan menolak atau mati di tengah jalan, CSV lama tidak diubah.
"""
import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "anime_dataset.csv"
URL = "https://api.jikan.moe/v4/top/anime?filter=bypopularity&limit=25&page={}"


def ambil(url, coba=5):
    for i in range(coba):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Anitopia/1.0 (tugas kuliah)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(2 * (i + 1))  # kena batas Jikan, tunggu lalu coba lagi
    raise RuntimeError(f"Jikan tidak menjawab setelah {coba} kali: {url}")


def nama(daftar):
    return ", ".join(x["name"] for x in daftar or []) or "UNKNOWN"


def kosong(v):
    return "UNKNOWN" if v in (None, "") else v


def ke_baris(x):
    """Satu anime Jikan -> satu baris berformat Kaggle Anime Dataset 2023."""
    gambar = x.get("images", {}).get("jpg", {})
    return {
        "anime_id": x["mal_id"],
        "Name": x.get("title"),
        "English name": kosong(x.get("title_english")),
        "Other name": kosong(x.get("title_japanese")),
        "Score": kosong(x.get("score")),
        "Genres": nama((x.get("genres") or []) + (x.get("explicit_genres") or [])),
        "Synopsis": kosong(x.get("synopsis")),
        "Type": kosong(x.get("type")),
        "Episodes": kosong(x.get("episodes")),
        "Aired": kosong((x.get("aired") or {}).get("string")),
        "Premiered": f"{x['season']} {x['year']}" if x.get("season") and x.get("year") else "UNKNOWN",
        "Status": kosong(x.get("status")),
        "Producers": nama(x.get("producers")),
        "Licensors": nama(x.get("licensors")),
        "Studios": nama(x.get("studios")),
        "Source": kosong(x.get("source")),
        "Duration": kosong(x.get("duration")),
        "Rating": kosong(x.get("rating")),
        "Rank": kosong(x.get("rank")),
        "Popularity": kosong(x.get("popularity")),
        "Favorites": x.get("favorites") or 0,
        "Scored By": kosong(x.get("scored_by")),
        "Members": x.get("members") or 0,
        "Image URL": gambar.get("large_image_url") or gambar.get("image_url"),
    }


def main():
    p = argparse.ArgumentParser(description="Perbarui dataset anime dari Jikan API")
    p.add_argument("--halaman", type=int, default=200, help="jumlah halaman Jikan, 25 anime per halaman")
    args = p.parse_args()

    baru = []
    for h in range(1, args.halaman + 1):
        data = ambil(URL.format(h))
        baru += [ke_baris(x) for x in data["data"]]
        print(f"\rHalaman {h}/{args.halaman}: {len(baru)} anime", end="", flush=True)
        if not data["pagination"]["has_next_page"]:
            break
        time.sleep(1.1)  # aman di bawah 60 permintaan per menit
    print()

    baru = pd.DataFrame(baru)
    lama = pd.read_csv(CSV) if CSV.exists() else baru.iloc[:0]
    gabung = pd.concat([baru, lama[~lama["anime_id"].isin(baru["anime_id"])]], ignore_index=True)
    gabung.to_csv(CSV, index=False)
    print(f"{CSV.name}: {len(lama)} baris lama, {len(baru)} dari Jikan, total {len(gabung)} baris")
    print("Lanjutkan dengan: python ml/train_model.py")


if __name__ == "__main__":
    main()
