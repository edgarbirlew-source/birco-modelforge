# ModelForge voice engine: Chatterbox-Nano (MIT) on CPU. Weights are baked into the image so a wake-up needs no download.
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0 \
 && pip install --no-cache-dir "chatterbox-tts @ git+https://github.com/resemble-ai/chatterbox.git@ab55923c27757c90cfcc407baa57dc25a7d25217"
ENV HF_HOME=/app/hf HF_HUB_DISABLE_TELEMETRY=1 PYTHONUNBUFFERED=1
RUN python -c "from chatterbox.tts_turbo import ChatterboxTurboTTS as C; C.from_pretrained(device='cpu', nano=True)"
ENV HF_HUB_OFFLINE=1
COPY server.py .
CMD ["python", "server.py"]
