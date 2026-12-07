# KaraokeIO oyun sunucusu (Dublaj), internette Caddy'nin arkasında.
# Yalnız oyunun ihtiyacı: ses ayırma (demucs, torch) burada YOK, ses işçisi yapar
# (deploy/oyun/README.md). Hep birlikte 2026-11-02'de kalktı: librosa, soundfile, segno gerekmiyor.
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
# argon2-cffi: üyelik (kio/hesap) parola özeti; üyelik bayrağı (KIO_HESAP) kapalıyken kullanılmaz
RUN pip install --no-cache-dir aiohttp numpy psutil cryptography argon2-cffi
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
