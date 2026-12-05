--
-- PostgreSQL database dump
--

\restrict ayJSTbMzKww5fDqNNgyBEZEzK4Oah2ylWWKS03w5PFkTbEANFpbzcbkZ5QKhXHH

-- Dumped from database version 19.0
-- Dumped by pg_dump version 19.0

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: recommendation_history; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recommendation_history (
    id integer NOT NULL,
    user_name character varying(100) NOT NULL,
    favorite_anime character varying(255),
    selected_genres character varying(255),
    mood_keywords text,
    era_preference character varying(50) DEFAULT 'All'::character varying NOT NULL,
    top_anime_title character varying(255) NOT NULL,
    top_anime_image character varying(500),
    match_score real NOT NULL,
    predicted_score real NOT NULL,
    predicted_tier character varying(50) NOT NULL,
    recommendations_json jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT recommendation_history_match_score_check CHECK (((match_score >= (0)::double precision) AND (match_score <= (100)::double precision)))
);


--
-- Name: TABLE recommendation_history; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.recommendation_history IS 'Input pengguna di halaman Rekomendasi beserta 5 hasil model AI';


--
-- Name: COLUMN recommendation_history.match_score; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON COLUMN public.recommendation_history.match_score IS 'Persen kecocokan rekomendasi teratas (0-100)';


--
-- Name: COLUMN recommendation_history.predicted_score; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON COLUMN public.recommendation_history.predicted_score IS 'Perkiraan skor dari model Random Forest untuk rekomendasi teratas';


--
-- Name: COLUMN recommendation_history.recommendations_json; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON COLUMN public.recommendation_history.recommendations_json IS 'Daftar 5 rekomendasi: judul, poster, kecocokan, skor, alasan';


--
-- Name: recommendation_history_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.recommendation_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: recommendation_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.recommendation_history_id_seq OWNED BY public.recommendation_history.id;


--
-- Name: recommendation_history id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recommendation_history ALTER COLUMN id SET DEFAULT nextval('public.recommendation_history_id_seq'::regclass);


--
-- Data for Name: recommendation_history; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.recommendation_history (id, user_name, favorite_anime, selected_genres, mood_keywords, era_preference, top_anime_title, top_anime_image, match_score, predicted_score, predicted_tier, recommendations_json, created_at) FROM stdin;
\.


--
-- Name: recommendation_history_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.recommendation_history_id_seq', 1, false);


--
-- Name: recommendation_history recommendation_history_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recommendation_history
    ADD CONSTRAINT recommendation_history_pkey PRIMARY KEY (id);


--
-- Name: idx_history_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_history_created ON public.recommendation_history USING btree (created_at DESC);


--
-- PostgreSQL database dump complete
--

\unrestrict ayJSTbMzKww5fDqNNgyBEZEzK4Oah2ylWWKS03w5PFkTbEANFpbzcbkZ5QKhXHH

