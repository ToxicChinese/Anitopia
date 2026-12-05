-- Anitopia: database hasil pemrosesan AI (Soal 2.ii dan 3)
--
-- Lokal (pgAdmin atau psql):
--   1. CREATE DATABASE db_anitopia;
--   2. Buka Query Tool di db_anitopia, jalankan file ini.
-- Supabase: buka SQL Editor, tempel isi file ini, Run.
--
-- File ini aman dijalankan berulang kali (tidak menghapus data).
-- Website juga menjalankannya sendiri saat halaman Rekomendasi pertama kali dibuka.
--
-- Untuk dikumpulkan bersama isinya, ekspor dengan:
--   pg_dump -U postgres -d db_anitopia -t recommendation_history > db_anitopia.sql

CREATE TABLE IF NOT EXISTS recommendation_history (
    id                   SERIAL PRIMARY KEY,
    user_name            VARCHAR(100)  NOT NULL,
    favorite_anime       VARCHAR(255),
    selected_genres      VARCHAR(255),
    mood_keywords        TEXT,
    era_preference       VARCHAR(50)   NOT NULL DEFAULT 'All',
    top_anime_title      VARCHAR(255)  NOT NULL,
    top_anime_image      VARCHAR(500),
    match_score          REAL          NOT NULL CHECK (match_score BETWEEN 0 AND 100),
    predicted_score      REAL          NOT NULL,
    predicted_tier       VARCHAR(50)   NOT NULL,
    recommendations_json JSONB         NOT NULL,
    owner_token          CHAR(64),
    created_at           TIMESTAMPTZ   NOT NULL DEFAULT now()
);

-- Tabel yang dibuat sebelum kolom owner_token ada ikut diperbarui
ALTER TABLE recommendation_history ADD COLUMN IF NOT EXISTS owner_token CHAR(64);

CREATE INDEX IF NOT EXISTS idx_history_created ON recommendation_history (created_at DESC);

-- Supabase membuka tabel di schema public lewat Data API. RLS tanpa policy menutup akses itu;
-- website tetap bisa membaca dan menulis karena terhubung sebagai pemilik tabel.
ALTER TABLE recommendation_history ENABLE ROW LEVEL SECURITY;

COMMENT ON TABLE recommendation_history IS 'Input pengguna di halaman Rekomendasi beserta 5 hasil model AI';
COMMENT ON COLUMN recommendation_history.match_score IS 'Persen kecocokan rekomendasi teratas (0-100)';
COMMENT ON COLUMN recommendation_history.predicted_score IS 'Perkiraan skor dari model Random Forest untuk rekomendasi teratas';
COMMENT ON COLUMN recommendation_history.recommendations_json IS 'Daftar 5 rekomendasi: judul, poster, kecocokan, skor, alasan';
COMMENT ON COLUMN recommendation_history.owner_token IS 'SHA-256 dari cookie browser pembuat; hanya browser itu yang boleh menghapus';
