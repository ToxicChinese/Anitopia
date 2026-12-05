"""Filter katalog, trending live dari Jikan, dan tautan tonton."""
import json
import re
import time
import urllib.request
from urllib.parse import quote

import ai
from fitur import bersihkan_sinopsis, era_dari_tahun, tier

URUTAN = {
    "skor": lambda a: -(a["skor"] or 0),
    "disukai": lambda a: -a["favorit"],
    "ditonton": lambda a: -a["anggota"],
    "terbaru": lambda a: (-a["tahun"], -a["anggota"]),
}


def _peringkat_cocok(a, kunci):
    """0 = judul diawali kata kunci, 1 = ada kata yang diawali kata kunci, 2 = sisanya."""
    judul = [a["judul"].lower(), (a["judul_en"] or "").lower()]
    if any(j.startswith(kunci) for j in judul):
        return 0
    return 1 if any(re.search(r"\b" + re.escape(kunci), j) for j in judul) else 2


def cari(q="", genre=(), tahun=None, era=None, urut="ditonton", halaman=1, per=24):
    kunci = q.strip().lower()
    hasil = []
    for a in ai.katalog()[0]:
        if kunci and kunci not in a["judul"].lower() and kunci not in (a["judul_en"] or "").lower() \
                and not any(kunci in s.lower() for s in a["studio"]):
            continue
        if genre and not set(genre) <= set(a["genre"]):
            continue
        if (tahun and a["tahun"] != tahun) or (era and a["era"] != era):
            continue
        hasil.append(a)
    hasil.sort(key=URUTAN.get(urut, URUTAN["ditonton"]))
    if kunci:
        hasil.sort(key=lambda a: _peringkat_cocok(a, kunci))  # sort stabil: urutan pilihan tetap di tiap peringkat
    awal = (halaman - 1) * per
    return [ai.ringkas(a) for a in hasil[awal:awal + per]], len(hasil)


def tautan_tonton(a):
    """Tautan pencarian di platform resmi. Ini pencarian judul, bukan jaminan tersedia."""
    judul = quote(a["judul_en"] or a["judul"])
    return [
        ["Crunchyroll", f"https://www.crunchyroll.com/search?q={judul}"],
        ["Netflix", f"https://www.netflix.com/search?q={judul}"],
        ["Bstation", f"https://www.bilibili.tv/id/search-result?q={judul}"],
        ["Muse Indonesia", f"https://www.youtube.com/@MuseIndonesia/search?query={quote(a['judul'])}"],
        ["MyAnimeList", a["mal_url"]],
    ]


# ---------------------------------------------------------------- trending hari ini
_cache = {"waktu": 0.0, "data": [], "sumber": ""}
CACHE_DETIK = 30 * 60


def _dari_jikan(x):
    tahun = x.get("year") or ((x.get("aired") or {}).get("prop", {}).get("from", {}).get("year"))
    gambar = x.get("images", {}).get("jpg", {})
    return {
        "id": x["mal_id"], "judul": x.get("title") or "", "judul_en": x.get("title_english"),
        "genre": [g["name"] for g in x.get("genres", [])],
        "studio": [s["name"] for s in x.get("studios", [])],
        "sinopsis": bersihkan_sinopsis(x.get("synopsis")),
        "skor": x.get("score"), "skor_oleh": x.get("scored_by"),
        "anggota": x.get("members") or 0, "favorit": x.get("favorites") or 0,
        "tahun": tahun, "musim": x.get("season"), "era": era_dari_tahun(tahun),
        "tipe": x.get("type"), "episode": x.get("episodes"), "status": x.get("status"),
        "rating": x.get("rating"), "sumber": x.get("source"),
        "poster": gambar.get("large_image_url") or gambar.get("image_url"),
        "mal_url": x.get("url") or f"https://myanimelist.net/anime/{x['mal_id']}",
    }


def trending():
    """Anime yang sedang tayang dan paling ramai di MyAnimeList, cache 30 menit."""
    if time.time() - _cache["waktu"] < CACHE_DETIK and _cache["data"]:
        return _cache["data"], _cache["sumber"]
    try:
        req = urllib.request.Request("https://api.jikan.moe/v4/top/anime?filter=airing&limit=15&sfw=true",
                                     headers={"User-Agent": "Anitopia/1.0 (tugas kuliah)"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = [_dari_jikan(x) for x in json.load(r)["data"]]
        sumber = "live"
    except Exception:
        # Jikan sedang sibuk atau tidak terjangkau: pakai anime terbaru di dataset
        data = sorted(ai.katalog()[0], key=lambda a: (-a["tahun"], -a["anggota"]))[:15]
        sumber = "cadangan"
    _cache.update(waktu=time.time(), data=data, sumber=sumber)
    return data, sumber


def detail(anime_id):
    di_katalog = ai.anime(anime_id)
    a = di_katalog or next((t for t in _cache["data"] if t["id"] == anime_id), None)
    if a is None:
        return None
    skor_ai = ai.prediksi_skor([a])[0]
    return a | {"skor_ai": skor_ai, "tier_ai": tier(skor_ai), "mirip": ai.mirip(a),
                "tonton": tautan_tonton(a), "di_katalog": di_katalog is not None}
