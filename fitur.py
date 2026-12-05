"""Aturan fitur yang dipakai bersama oleh ml/train_model.py dan website.

Disimpan di satu tempat supaya data latih dan data saat prediksi
selalu dibentuk dengan cara yang sama.
"""
import math
import re

import numpy as np

ERA = ["1990s", "2000s", "2010s", "2020s"]
TIPE = ["TV", "Movie", "ONA", "OVA"]
# Sinopsis sependek "3rd season of X" hampir hanya berisi token genre, sehingga terlihat
# sangat mirip dengan apa pun yang genre-nya sama. Anime seperti itu tidak direkomendasikan.
MIN_SINOPSIS = 200
# MMR: 5 rekomendasi dipilih dari 30 kandidat teratas. lam 0,7 dipilih lewat uji di data uji:
# keragaman naik dengan rata-rata cosine ke kueri hampir tidak berubah.
LAMBDA_MMR = 0.7
KOLAM_MMR = 30


def era_dari_tahun(tahun):
    if not tahun or tahun < 1990:
        return None
    return f"{min(tahun // 10 * 10, 2020)}s"


def token(awalan, teks):
    # "Slice of Life" -> "g_sliceoflife", supaya genre/studio jadi satu kata di TF-IDF
    return awalan + re.sub(r"\W+", "", teks.lower())


# "Award Winning" itu label penghargaan, bukan isi cerita, jadi tidak ikut menentukan kemiripan
BUKAN_ISI = {"Award Winning"}


def teks_fitur(genre, studio, sinopsis, pakai_genre=True):
    """Gabungan teks berbobot: genre 3x, studio 2x, sinopsis 1x."""
    bagian = []
    if pakai_genre:
        bagian += [token("g_", g) for g in genre if g not in BUKAN_ISI] * 3
    bagian += [token("s_", s) for s in studio] * 2
    bagian.append(sinopsis or "")
    return " ".join(bagian)


def bobot_populer(anggota):
    """Pengali 0.75 sampai 1.0 dari log jumlah anggota. Dipakai saat mengurutkan rekomendasi
    supaya recap atau OVA kecil tidak mengalahkan seri utamanya hanya karena teksnya pendek."""
    log = np.log1p(np.asarray(anggota, dtype=float))
    return 0.75 + 0.25 * (log - log.min()) / (log.max() - log.min())


def bersihkan_sinopsis(teks):
    teks = re.sub(r"<[^>]+>", " ", teks or "")
    teks = re.sub(r"\[Written by MAL Rewrite\]", " ", teks, flags=re.I)
    teks = re.sub(r"\((Source|Sumber):[^)]*\)", " ", teks, flags=re.I)
    teks = re.sub(r"No synopsis (information )?has been added.*", " ", teks, flags=re.I)
    return re.sub(r"\s+", " ", teks).strip()


def inti_judul(judul):
    """Nama waralaba kasar: 'Shingeki no Kyojin Season 3 Part 2' -> 'shingeki no kyojin'."""
    t = judul.lower().split(":")[0]
    t = re.sub(r"\b(season|part|cour)\s*\d+\b", " ", t)
    t = re.sub(r"\b\d+(st|nd|rd|th)\s+season\b", " ", t)
    t = re.sub(r"\b(movie|the movie|film|ova|specials?|final season|ii+|iv|2nd|3rd)\b", " ", t)
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = re.sub(r"\b\d+\b", " ", t)
    return re.sub(r"\s+", " ", t).strip() or judul.lower()


def normal_judul(judul):
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", judul.lower()).split())


def waralaba_sama(inti_kueri, inti_lain, judul_lain):
    """True kalau anime lain masih satu waralaba, misalnya 'The Last: Naruto the Movie' untuk Naruto."""
    if inti_kueri == inti_lain:
        return True
    return len(inti_kueri) >= 4 and f" {inti_kueri} " in f" {judul_lain} "


def tier(skor):
    if skor is None:
        return None
    if skor >= 8.5:
        return "Masterpiece"
    if skor >= 8.0:
        return "Must Watch"
    if skor >= 7.5:
        return "Great"
    return "Recommended"


def baris_prediktor(a):
    """Satu baris input model prediksi skor dari satu anime (dict katalog)."""
    return [
        teks_fitur(a["genre"], a["studio"], a["sinopsis"]),
        math.log1p(a["anggota"] or 0),
        math.log1p(a["favorit"] or 0),
        math.log1p(a["episode"] or 12),
        a["tahun"] or 2010,
        a["tipe"] if a["tipe"] in TIPE else "TV",
    ]
