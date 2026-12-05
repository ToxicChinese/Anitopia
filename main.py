"""Anitopia: katalog dan rekomendasi anime. FastAPI + Jinja2 + model AI + PostgreSQL.

Jalankan lokal: uvicorn main:app --reload
Di Vercel, objek `app` di file ini dipakai langsung sebagai entrypoint.
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config import STATIC
from routers import api, halaman

app = FastAPI(
    title="Anitopia API",
    description="Katalog anime MyAnimeList, rekomendasi content-based, dan prediksi skor.",
    version="1.0",
)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.include_router(halaman.router)
app.include_router(api.router)
