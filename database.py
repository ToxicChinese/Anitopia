"""Koneksi PostgreSQL dengan psycopg2 (pola yang sama dengan materi Praktek 6)."""
import psycopg2
from psycopg2.extras import Json, RealDictCursor

from config import DATABASE_URL, ROOT

_tabel_siap = False


def _jalankan(sql, params=None, ambil=None):
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor, connect_timeout=8)
    try:
        with conn, conn.cursor() as cur:  # "with conn" = commit kalau sukses, rollback kalau error
            cur.execute(sql, params)
            if ambil == "satu":
                return cur.fetchone()
            if ambil == "semua":
                return cur.fetchall()
            return cur.rowcount
    finally:
        conn.close()


def pastikan_tabel():
    global _tabel_siap
    if not _tabel_siap:
        _jalankan((ROOT / "schema.sql").read_text("utf-8"))
        _tabel_siap = True


def simpan_riwayat(d):
    pastikan_tabel()
    sql = """INSERT INTO recommendation_history
             (user_name, favorite_anime, selected_genres, mood_keywords, era_preference,
              top_anime_title, top_anime_image, match_score, predicted_score, predicted_tier,
              recommendations_json, owner_token)
             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id"""
    teratas = d["hasil"][0]
    return _jalankan(sql, (
        d["nama"], d["favorit"], ", ".join(d["genre"]) or None, d["suasana"] or None, d["era"] or "All",
        teratas["judul"], teratas["poster"], teratas["cocok"], teratas["skor_ai"], teratas["tier_ai"],
        Json(d["hasil"]), d["pemilik"],
    ), "satu")["id"]


def semua_riwayat():
    pastikan_tabel()
    return _jalankan("SELECT * FROM recommendation_history ORDER BY created_at DESC, id DESC", ambil="semua")


def satu_riwayat(rid):
    pastikan_tabel()
    return _jalankan("SELECT * FROM recommendation_history WHERE id = %s", (rid,), "satu")


def hapus_riwayat(rid, pemilik):
    """Hanya menghapus kalau owner_token cocok. Riwayat lama tanpa pemilik dihapus lewat pgAdmin."""
    pastikan_tabel()
    return _jalankan("DELETE FROM recommendation_history WHERE id = %s AND owner_token = %s", (rid, pemilik))


def cek():
    return _jalankan("SELECT version() AS v", ambil="satu")["v"].split(" on ")[0]
