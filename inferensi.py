"""Menjalankan model hasil training hanya dengan numpy.

Model dilatih dengan scikit-learn (ml/train_model.py), lalu parameternya diekspor ke array numpy:
kosakata dan IDF TF-IDF, matriks TF-IDF katalog, komponen SVD, skala StandardScaler, dan pohon
Random Forest. Dengan begitu server tidak perlu memasang scikit-learn dan SciPy (sekitar 140 MB),
sehingga muat di batas ukuran fungsi Vercel. train_model.py memastikan hasil di sini sama dengan
hasil scikit-learn sebelum file .joblib disimpan.
"""
import re

import numpy as np

TOKEN = re.compile(r"(?u)\b\w\w+\b")  # token_pattern bawaan TfidfVectorizer


# ---------------------------------------------------------------- TF-IDF
def normal(v):
    n = np.linalg.norm(v)
    return v / n if n else v


def tfidf(teks, m):
    """Sama dengan TfidfVectorizer(stop_words='english', ngram_range=(1, 2), sublinear_tf=True)."""
    kata = [t for t in TOKEN.findall(teks.lower()) if t not in m["stop"]]
    v = np.zeros(len(m["idf"]))
    for t in kata + [f"{a} {b}" for a, b in zip(kata, kata[1:])]:
        j = m["kosakata"].get(t)
        if j is not None:
            v[j] += 1
    ada = v > 0
    v[ada] = (1 + np.log(v[ada])) * m["idf"][ada]
    return normal(v)


def baris(m, i):
    """Baris ke-i matriks TF-IDF katalog (disimpan sebagai CSR) dalam bentuk vektor padat."""
    v = np.zeros(len(m["idf"]))
    a, b = m["indptr"][i], m["indptr"][i + 1]
    v[m["indices"][a:b]] = m["data"][a:b]
    return v


def kemiripan(m, q):
    """Cosine similarity q dengan semua anime. Semua vektor sudah ternormalisasi, jadi cukup dot product."""
    hasil = np.add.reduceat(m["data"] * q[m["indices"]], m["indptr"][:-1])
    hasil[np.diff(m["indptr"]) == 0] = 0  # reduceat salah hitung untuk baris kosong
    return hasil


def vektor_kueri(m, baris_favorit=None, teks=""):
    """60% vektor anime favorit + 40% vektor teks (genre pilihan dan kata kunci suasana).
    baris_favorit boleh satu nomor baris atau daftar (sampai 3 favorit, dirata-rata)."""
    bagian = []
    if baris_favorit is not None and np.size(baris_favorit):
        bagian.append(0.6 * normal(sum(baris(m, i) for i in np.atleast_1d(baris_favorit))))
    if teks.strip():
        bagian.append(0.4 * tfidf(teks, m))
    return normal(sum(bagian)) if bagian else None


def mmr(relevan, mirip, k, lam):
    """Maximal Marginal Relevance (Carbonell dan Goldstein, SIGIR 1998).
    relevan: skor tiap kandidat; mirip: matriks cosine antarkandidat. Setiap langkah memilih
    kandidat dengan lam * relevansi - (1 - lam) * kemiripan terbesar dengan yang sudah terpilih.
    Mengembalikan posisi kandidat terpilih, urut sesuai urutan pemilihan."""
    puncak = relevan.max()
    relevan = relevan / puncak if puncak > 0 else relevan
    pilih = []
    while len(pilih) < min(k, len(relevan)):
        nilai = lam * relevan - (1 - lam) * (mirip[:, pilih].max(axis=1) if pilih else 0)
        nilai[pilih] = -np.inf
        pilih.append(int(np.argmax(nilai)))
    return pilih


# ---------------------------------------------------------------- prediksi skor
def fitur_prediktor(b, p):
    """[teks, log anggota, log favorit, log episode, tahun, tipe] -> vektor fitur model."""
    teks, *angka, tipe = b
    topik = p["svd"] @ tfidf(teks, p["tfidf"])
    skala = (np.array(angka, dtype=float) - p["rata"]) / p["skala"]
    satu = np.array([tipe == t for t in p["tipe"]], dtype=float)
    return np.concatenate([topik, skala, satu])


def prediksi(p, daftar_baris):
    X = np.array([fitur_prediktor(b, p) for b in daftar_baris])
    if p["jenis"] == "ridge":
        return X @ p["koef"] + p["intersep"]
    X = X.astype(np.float32)  # pohon scikit-learn membandingkan fitur dalam float32
    hasil = np.zeros(len(X))
    for kiri, kanan, fitur, ambang, nilai in p["pohon"]:
        for n, x in enumerate(X):
            simpul = 0
            while kiri[simpul] != -1:
                simpul = kiri[simpul] if x[fitur[simpul]] <= ambang[simpul] else kanan[simpul]
            hasil[n] += nilai[simpul]
    return hasil / len(p["pohon"])
