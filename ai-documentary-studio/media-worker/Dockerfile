FROM python:3.11-slim

# System deps: ffmpeg + fonts for subtitle burn-in / thumbnails
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu \
 && rm -rf /var/lib/apt/lists/*

# Python deps
RUN pip install --no-cache-dir \
      fastapi==0.115.* \
      "uvicorn[standard]==0.30.*" \
      pydantic==2.* \
      edge-tts \
      faster-whisper

COPY app.py /app/app.py
WORKDIR /app

ENV RENDERS_DIR=/data/renders \
    EDGE_TTS_VOICE=en-US-GuyNeural \
    WHISPER_MODEL=medium

EXPOSE 8090
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8090"]
