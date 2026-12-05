"""Memuat model hasil ml/train_model.py dan menjalankannya untuk website."""
import json
from functools import lru_cache

import joblib
import numpy as np

import inferensi
from config import DATA, MODELS
from fitur import KOLAM_MMR, LAMBDA_MMR, baris_prediktor, inti_judul, teks_fitur, tier, waralaba_sama


@lru_cache
def katalog():
    data = json.loads((DATA / "katalog.json").read_text("utf-8"))
    return data, {a["id"]: i for i, a in enumerate(data)}


@lru_cache
def rekomender():
    return joblib.load(MODELS / "recommender.joblib")


@lru_cache
def prediktor():
    return joblib.load(MODELS / "score_predictor.joblib")


@lru_cache
def metrik():
    return json.loads((MODELS / "metrics.json").read_text("utf-8"))


@lru_cache
def statistik():
    return json.loads((MODELS / "dataset_stats.json").read_text("utf-8"))


def anime(anime_id):
    data, indeks = katalog()
    i = indeks.get(anime_id)
    return None if i is None else data[i]


def cari_judul(teks):
    """Cocokkan judul yang diketik pengguna dengan katalog (romaji atau Inggris).
    Kalau tidak ada yang persis sama, ambil anime terpopuler yang judulnya mengandung teks itu."""
    kunci = (teks or "").strip().lower()
    if not kunci:
        return None
    data = katalog()[0]  # sudah urut dari anggota terbanyak
    for a in data:
        if kunci in (a["judul"].lower(), (a["judul_en"] or "").lower()):
            return a
    if len(kunci) >= 3:
        for a in data:
            if kunci in a["judul"].lower() or kunci in (a["judul_en"] or "").lower():
                return a
    return None


MAKS_FAVORIT = 3


def cari_favorit(teks):
    """'Violet Evergarden, Frieren' -> ([anime, anime], [judul yang tidak ditemukan])."""
    utuh = cari_judul(teks)  # ada judul yang memang mengandung koma, jadi coba utuh dulu
    if utuh:
        return [utuh], []
    ketemu, hilang = [], []
    for bagian in (b.strip() for b in (teks or "").split(",")):
        if bagian:
            a = cari_judul(bagian)
            if a and a not in ketemu:
                ketemu.append(a)
            elif not a:
                hilang.append(bagian)
    return ketemu, hilang


def prediksi_skor(daftar):
    return [round(float(v), 2) for v in inferensi.prediksi(prediktor(), [baris_prediktor(a) for a in daftar])]


def persen_cocok(cosine, jenis):
    # Posisi cosine ini di antara cosine top-5 yang biasa muncul untuk jenis kueri yang sama
    return int(round(float(np.interp(cosine, rekomender()["kalibrasi"][jenis], np.arange(101)))))


def _cari(q, kecuali, era=None, k=5):
    r = rekomender()
    data = katalog()[0]
    sims = inferensi.kemiripan(r, q)
    relevan = sims * r["populer"] * r["kandidat"]
    dipakai, kolam = set(kecuali), []
    for j in np.argsort(-relevan):
        if sims[j] <= 0 or not r["kandidat"][j] or len(kolam) == KOLAM_MMR:
            break
        if (era and data[j]["era"] != era) or any(waralaba_sama(i, r["inti"][j], r["judul"][j]) for i in dipakai):
            continue
        dipakai.add(r["inti"][j])  # satu judul per waralaba, supaya tidak berisi sekuel semua
        kolam.append(j)
    if not kolam:
        return []
    V = np.array([inferensi.baris(r, j) for j in kolam])
    terpilih = [kolam[p] for p in inferensi.mmr(relevan[kolam], V @ V.T, k, LAMBDA_MMR)]
    # Popularitas dan MMR hanya ikut memilih 5 anime; tampilannya diurutkan dari yang paling mirip
    return sorted(((j, float(sims[j])) for j in terpilih), key=lambda h: -h[1])


def _kata_kunci(q, j, n=3):
    r = rekomender()
    kali = q * inferensi.baris(r, j)
    kata = []
    for c in np.argsort(-kali)[:40]:
        if kali[c] <= 0:
            break
        t = r["istilah"][c]
        if "g_" in t or "s_" in t or any(t in k or k in t for k in kata):
            continue  # lewati token genre/studio dan kata yang sudah tercakup frasa lain
        kata.append(t)
        if len(kata) == n:
            break
    return kata


def rekomendasi(favorit=(), genre=(), suasana="", era=None, k=5):
    """Top-k rekomendasi dari daftar anime favorit, genre pilihan, dan kata kunci suasana."""
    r = rekomender()
    baris = [katalog()[1][a["id"]] for a in favorit]
    q = inferensi.vektor_kueri(r, baris, teks_fitur(genre, [], suasana))
    if q is None:
        return []
    jenis = "favorit" if favorit else ("genre" if genre else "kata")

    kecuali = {inti_judul(a["judul"]) for a in favorit}
    temuan = _cari(q, kecuali, era, k)
    data = katalog()[0]
    daftar = [data[j] for j, _ in temuan]
    skor_ai = prediksi_skor(daftar) if daftar else []
    genre_acuan = set(genre).union(*(a["genre"] for a in favorit))
    studio_acuan = set().union(*(a["studio"] for a in favorit))

    hasil = []
    for (j, cos), a, ai in zip(temuan, daftar, skor_ai):
        alasan = []
        sama = [g for g in a["genre"] if g in genre_acuan]
        if sama:
            alasan.append(["Genre sama", ", ".join(sama)])
        kata = _kata_kunci(q, j)
        if kata:
            alasan.append(["Kata kunci", ", ".join(kata)])
        studio = sorted(set(a["studio"]) & studio_acuan)
        if studio:
            alasan.append(["Studio sama", ", ".join(studio)])
        hasil.append({
            "id": a["id"], "judul": a["judul"], "judul_en": a["judul_en"], "poster": a["poster"],
            "tahun": a["tahun"], "era": a["era"], "tipe": a["tipe"], "episode": a["episode"],
            "genre": a["genre"], "skor": a["skor"], "skor_ai": ai, "tier_ai": tier(ai),
            "cocok": persen_cocok(cos, jenis), "cosine": round(cos, 4), "alasan": alasan,
            "mal_url": a["mal_url"],
        })
    return hasil


def mirip(a, k=6):
    """Anime serupa untuk modal detail. Anime di luar katalog (trending) dicari lewat teksnya."""
    r = rekomender()
    i = katalog()[1].get(a["id"])
    if i is not None:
        q = inferensi.baris(r, i)
    else:
        q = inferensi.tfidf(teks_fitur(a["genre"], a["studio"], a["sinopsis"]), r)
    data = katalog()[0]
    return [ringkas(data[j]) | {"cocok": persen_cocok(cos, "favorit")}
            for j, cos in _cari(q, {inti_judul(a["judul"])}, k=k)]


def ringkas(a):
    kunci = ("id", "judul", "judul_en", "poster", "tahun", "era", "tipe", "skor", "anggota", "favorit")
    return {k: a.get(k) for k in kunci} | {"genre": a["genre"][:3]}


@lru_cache
def daftar_genre():
    hitung = {}
    for a in katalog()[0]:
        for g in a["genre"]:
            hitung[g] = hitung.get(g, 0) + 1
    return sorted(hitung, key=lambda g: -hitung[g])
