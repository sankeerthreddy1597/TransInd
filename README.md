# TransInd

Real-time Telugu → English speech translation. Browser mic → Telugu ASR → English MT → live display.

## Quickstart

### Prerequisites
- Python 3.11+
- Node.js 20+
- ~2GB free disk (model downloads)

### Dev setup

```bash
cp .env.example .env
bash scripts/setup_dev.sh
```

### Run locally

Terminal 1 — bridge:
```bash
source .venv/bin/activate
uvicorn services.bridge.main:app --port 8001 --reload
```

Terminal 2 — frontend:
```bash
cd frontend && npm run dev
```

Open [http://localhost:5173](http://localhost:5173), click Record, and speak Telugu.

### Smoke test

```bash
source .venv/bin/activate
python scripts/test_pipeline.py
```

### Docker (CPU mode)

```bash
docker compose up
```

Open [http://localhost](http://localhost).

### Docker (GPU mode)

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up
```

## Architecture

```
Browser (React/Vite)
  └── MediaRecorder → PCM16 chunks
        └── WebSocket → FastAPI Bridge (port 8001)
              ├── ASR: faster-whisper (vasista22/whisper-telugu-small)
              └── MT:  IndicTrans2 200M distilled
```

## WebSocket protocol

**Client → Bridge**
- `{"type": "session.start"}` — begin session
- `{"type": "audio.chunk", "data": "<base64 PCM16>"}` — audio chunk
- `{"type": "session.end"}` — flush and close

**Bridge → Client**
- `{"type": "session.ready", "asr_backend": "...", "mt_backend": "..."}` — ready
- `{"type": "transcription.delta", "delta": "...", "is_final": bool}` — Telugu text
- `{"type": "translation.delta", "delta": "...", "is_final": bool}` — English text
- `{"type": "error", "message": "...", "code": "..."}` — error

## Phases

| Phase | Goal | Status |
|-------|------|--------|
| 1 | CPU prototype (faster-whisper + IndicTrans2) | In progress |
| 2 | Frontend polish | Pending |
| 3 | LoRA fine-tune Voxtral Mini 4B | Pending |
| 4 | HuggingFace Hub + Gradio demo | Pending |
| 5 | vLLM /v1/realtime integration | Pending |
| 6 | Docker production deployment | Pending |
