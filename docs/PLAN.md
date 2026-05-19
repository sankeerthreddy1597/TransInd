# TransInd — Project Plan
**Telugu → English Live Audio Translation System**

> This document is the single source of truth for Claude Code.
> Work through phases sequentially. Each phase is self-contained and leaves the system in a runnable state before moving to the next.

---

## Project overview

TransInd is a real-time speech translation pipeline that:
1. Captures Telugu audio from a browser microphone
2. Transcribes it to Telugu text (ASR)
3. Translates it to English (MT)
4. Streams both the Telugu transcript and English translation live to the UI

The architecture is **cascaded** (ASR + MT as separate stages) and **streaming-first** (WebSocket throughout). Each stage is independently swappable so the system can evolve from a CPU prototype to a GPU-accelerated production deployment without rewriting the API or frontend.

---

## Final end-state architecture

```
Browser (React/Vite)
  └── MediaRecorder → PCM16 chunks
        └── WebSocket → FastAPI Bridge (port 8001)
              ├── Stage A: ASR
              │     Week 1:  faster-whisper (vasista22/whisper-telugu-small) on CPU
              │     Week 5+: vLLM /v1/realtime (fine-tuned Voxtral Mini 4B) on GPU
              └── Stage B: MT
                    Week 1:  IndicTrans2 200M distilled, CPU inference
                    Future:  Domain-fine-tuned variant, served via vLLM or HF Inference
```

The FastAPI bridge is the stable integration point. ASR and MT backends are plugins behind abstract interfaces — swapping them requires only a config change, not a code rewrite.

---

## Repository structure

```
TransInd/
├── docs/
│   └── PLAN.md                  ← this file
│
├── services/
│   ├── bridge/                  ← FastAPI WebSocket bridge (the stable core)
│   │   ├── main.py              ← FastAPI app, WebSocket endpoint
│   │   ├── session.py           ← per-connection session manager
│   │   ├── asr/
│   │   │   ├── base.py          ← ASRBackend abstract base class
│   │   │   ├── faster_whisper.py← Week 1: CPU backend
│   │   │   └── vllm_realtime.py ← Week 5+: vLLM /v1/realtime backend
│   │   ├── mt/
│   │   │   ├── base.py          ← MTBackend abstract base class
│   │   │   ├── indictrans2.py   ← Week 1+: IndicTrans2 inference
│   │   │   └── vllm_mt.py       ← Future: vLLM-served MT
│   │   ├── config.py            ← env-driven config (backend selection, model paths)
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   │
│   └── vllm/                    ← Week 5+: vLLM ASR server (separate process)
│       ├── serve.sh             ← vllm serve command with correct flags
│       ├── config.yaml          ← model, dtype, port settings
│       └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── RecordButton.tsx
│   │   │   ├── Waveform.tsx
│   │   │   ├── TranscriptPanel.tsx  ← Telugu text (live)
│   │   │   └── TranslationPanel.tsx ← English text (live)
│   │   ├── hooks/
│   │   │   ├── useAudioCapture.ts   ← MediaRecorder + PCM16 conversion
│   │   │   └── useTranslationWS.ts  ← WebSocket client, message handling
│   │   └── lib/
│   │       └── audio.ts             ← float32 → PCM16, chunking helpers
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   └── Dockerfile
│
├── training/                    ← Week 3: LoRA fine-tuning scripts
│   ├── asr/
│   │   ├── prepare_dataset.py   ← FLEURS te_in + CommonVoice Telugu → HF dataset
│   │   ├── train_lora.py        ← LoRA fine-tune on Voxtral Mini
│   │   ├── evaluate.py          ← WER evaluation before/after
│   │   └── push_to_hub.py       ← merge + publish to HuggingFace Hub
│   └── mt/
│       └── finetune_indictrans2.py  ← optional domain fine-tune
│
├── scripts/
│   ├── setup_dev.sh             ← installs all deps, downloads models
│   └── test_pipeline.py         ← end-to-end smoke test with a sample .wav file
│
├── docker-compose.yml           ← Week 6: wires all services together
├── docker-compose.gpu.yml       ← GPU override for vLLM service
├── nginx.conf                   ← reverse proxy config (Week 6)
└── .env.example                 ← all config knobs documented
```

---

## Phases

---

### Phase 1 — CPU prototype (Week 1)
**Goal:** End-to-end pipeline running locally on CPU. Browser mic → Telugu ASR → English MT → live display. No training, no GPU required.

**What to build:**

#### 1.1 — Project scaffold
- Create the full directory structure above (empty files where needed, so the shape is visible from day one)
- Create `.env.example` with all config vars
- Create `docker-compose.yml` skeleton (services defined, not yet wired)
- Add a root `README.md` with a quickstart

#### 1.2 — Bridge service (FastAPI)

**`services/bridge/config.py`**
```python
# All config read from environment variables with sensible defaults
ASR_BACKEND: str          # "faster_whisper" | "vllm_realtime"
ASR_MODEL: str            # e.g. "vasista22/whisper-telugu-small"
MT_BACKEND: str           # "indictrans2" | "vllm_mt"
MT_MODEL: str             # e.g. "ai4bharat/indictrans2-indic-en-dist-200M"
BRIDGE_PORT: int          # 8001
VLLM_ASR_URL: str         # ws://localhost:8000/v1/realtime (Week 5+)
SENTENCE_BUFFER_MS: int   # 1500 — wait this long after silence before translating
```

**`services/bridge/asr/base.py`**
```python
from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator

class ASRBackend(ABC):
    @abstractmethod
    async def transcribe_stream(
        self, audio_chunks: AsyncGenerator[bytes, None]
    ) -> AsyncGenerator[str, None]:
        """Yield Telugu text fragments as they are transcribed."""
        ...
```

**`services/bridge/asr/faster_whisper.py`**
- Implement `ASRBackend` using `faster-whisper`
- Model: `vasista22/whisper-telugu-small` (downloaded to `~/.cache/huggingface/` on first run)
- Use `WhisperModel(model, device="cpu", compute_type="int8")` for efficiency
- Accept PCM16 audio bytes, decode to float32, feed to whisper in 30s segments using a sliding buffer
- Yield transcribed Telugu text fragments

**`services/bridge/asr/vllm_realtime.py`** *(stub for Week 5)*
- Implement `ASRBackend` by proxying to `ws://{VLLM_ASR_URL}/v1/realtime`
- Follow the OpenAI Realtime API protocol: `session.update` → `input_audio_buffer.append` → receive `transcription.delta`
- Leave as `raise NotImplementedError` if `ASR_BACKEND != "vllm_realtime"`

**`services/bridge/mt/base.py`**
```python
from abc import ABC, abstractmethod

class MTBackend(ABC):
    @abstractmethod
    async def translate(self, telugu_text: str) -> str:
        """Translate a Telugu sentence/clause to English."""
        ...
```

**`services/bridge/mt/indictrans2.py`**
- Implement `MTBackend` using `IndicTransToolkit` and `ai4bharat/indictrans2-indic-en-dist-200M`
- Load model once at startup (not per-request)
- Input language tag: `tel_Telu`, output: `eng_Latn`
- Run inference synchronously in a threadpool executor (avoid blocking the event loop)

**`services/bridge/session.py`**
- Per-WebSocket session class
- Owns an `ASRBackend` instance and `MTBackend` instance
- Audio chunking buffer: accumulates PCM16 bytes from client messages
- Sentence buffer: accumulates Telugu text fragments; flushes to MT when a sentence boundary is detected (`.`, `?`, `!`, or `SENTENCE_BUFFER_MS` of silence)
- On flush: calls `mt.translate(buffered_telugu)`, sends result back to client as `{"type": "translation.delta", "delta": "..."}` and `{"type": "transcription.delta", "delta": "..."}`

**`services/bridge/main.py`**
```python
# WebSocket protocol (client → server):
# {"type": "session.start"}
# {"type": "audio.chunk", "data": "<base64 PCM16>"}
# {"type": "session.end"}

# WebSocket protocol (server → client):
# {"type": "transcription.delta", "delta": "..."}   ← Telugu text fragment
# {"type": "translation.delta",   "delta": "..."}   ← English text fragment
# {"type": "session.ready"}
# {"type": "error", "message": "..."}
```

**`services/bridge/requirements.txt`**
```
fastapi>=0.111
uvicorn[standard]
websockets
faster-whisper
torch --index-url https://download.pytorch.org/whl/cpu
transformers
IndicTransToolkit   # pip install git+https://github.com/VarunGumma/IndicTransToolkit
sentencepiece
sacremoses
```

#### 1.3 — Frontend (React + Vite + Tailwind)

**`frontend/src/lib/audio.ts`**
- `float32ToPcm16(buffer: Float32Array): ArrayBuffer` — converts Web Audio float32 samples to signed 16-bit PCM
- `createAudioWorklet(ctx: AudioContext): AudioWorkletNode` — processes mic input at 16kHz

**`frontend/src/hooks/useAudioCapture.ts`**
- `getUserMedia({ audio: true })`
- Create `AudioContext` at 16kHz sample rate
- Route mic → ScriptProcessor or AudioWorklet → convert to PCM16 → yield chunks

**`frontend/src/hooks/useTranslationWS.ts`**
- Connect to `ws://localhost:8001/ws`
- On `session.start` message from app: send `{"type": "session.start"}`
- Feed audio chunks: send `{"type": "audio.chunk", "data": base64(pcm16)}`
- Receive `transcription.delta` → append to Telugu state
- Receive `translation.delta` → append to English state
- Expose: `{ teluguText, englishText, isConnected, startSession, stopSession }`

**`frontend/src/App.tsx`**
- Two-column layout: Telugu transcript (left), English translation (right)
- Record button with active state indicator
- Waveform visualizer using Web Audio AnalyserNode (bars or line, your choice)
- Both text panels scroll to bottom as text appears
- Blinking cursor at end of in-progress text

**UI states:**
- Idle: record button, both panels empty, connection status dot
- Recording: animated waveform, text appearing live, stop button
- Error: red banner with message

#### 1.4 — Smoke test script

**`scripts/test_pipeline.py`**
- Load a sample Telugu `.wav` file (include one in `scripts/samples/`)
- Send it through the bridge as if it were a WebSocket client
- Print Telugu transcript and English translation to stdout
- Assert neither is empty
- Use as CI check later

#### 1.5 — Developer setup

**`scripts/setup_dev.sh`**
```bash
#!/usr/bin/env bash
# Creates venv, installs all deps, downloads models to cache
python -m venv .venv
source .venv/bin/activate
pip install -r services/bridge/requirements.txt
cd frontend && npm install
# Pre-download models (avoids cold-start delay)
python -c "from faster_whisper import WhisperModel; WhisperModel('vasista22/whisper-telugu-small', device='cpu')"
```

**`.env.example`**
```bash
# === Bridge ===
ASR_BACKEND=faster_whisper
ASR_MODEL=vasista22/whisper-telugu-small
MT_BACKEND=indictrans2
MT_MODEL=ai4bharat/indictrans2-indic-en-dist-200M
BRIDGE_PORT=8001
SENTENCE_BUFFER_MS=1500

# === vLLM (Phase 5+) ===
VLLM_ASR_URL=ws://localhost:8000/v1/realtime
VLLM_ASR_MODEL=your-org/voxtral-telugu

# === Frontend ===
VITE_BRIDGE_WS_URL=ws://localhost:8001/ws
```

**Phase 1 done when:**
- [ ] `scripts/setup_dev.sh` runs without errors
- [ ] `uvicorn services.bridge.main:app --port 8001` starts
- [ ] `cd frontend && npm run dev` starts
- [ ] Browser mic → Telugu text → English text works end to end
- [ ] `python scripts/test_pipeline.py` passes

---

### Phase 2 — Frontend polish (Week 2)
**Goal:** Production-quality UI. Looks good enough to demo.

- Add confidence score display (whisper returns word-level confidence — show low-confidence words in muted color)
- Add copy-to-clipboard for both panels
- Add session history: list of past translation pairs (local state, no persistence yet)
- Mobile-responsive layout
- Keyboard shortcut: Space to start/stop recording
- Loading state while models warm up on first request (bridge exposes a `GET /health` endpoint that returns `{"asr_ready": bool, "mt_ready": bool}`)
- Add `GET /health` to bridge

**Phase 2 done when:**
- [ ] Looks good on mobile and desktop
- [ ] Health check shows model warm state
- [ ] Session history shows last N pairs

---

### Phase 3 — LoRA fine-tune (Week 3)
**Goal:** Fine-tune Voxtral Mini 4B on Telugu audio data. Improve WER.

**`training/asr/prepare_dataset.py`**
- Load `google/fleurs` with config `te_in`
- Load `mozilla-foundation/common_voice_13_0` with lang `te`
- Resample all audio to 16kHz mono
- Filter clips shorter than 1s or longer than 30s
- Output: HuggingFace `DatasetDict` saved to `training/data/telugu_asr/`

**`training/asr/train_lora.py`**
```python
# Key config:
BASE_MODEL = "mistralai/Voxtral-Mini-4B-Realtime-2602"
LORA_R = 32
LORA_ALPHA = 32
USE_RSLORA = True
TARGET_MODULES = [
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj",
    "multi_modal_projector.linear_1",
    "multi_modal_projector.linear_2",
]
# Audio tower: frozen (do not add LoRA adapters to encoder)
# Learning rate: 5e-5
# Batch size: 4 with gradient accumulation 4 = effective batch 16
# Mixed precision: bf16
# Epochs: 3 (eval WER each epoch, save best)
```

- Use `peft.get_peft_model` with `LoraConfig`
- Trainer: HuggingFace `Seq2SeqTrainer`
- Eval metric: WER via `jiwer`
- Save checkpoints to `training/checkpoints/voxtral-telugu-lora/`

**`training/asr/evaluate.py`**
- Load base model, compute WER on FLEURS te_in test split
- Load fine-tuned model, compute WER on same split
- Print before/after table

**`training/asr/push_to_hub.py`**
- Merge LoRA weights: `merged = model.merge_and_unload()`
- Push to `your-hf-org/voxtral-mini-telugu`
- Push tokenizer
- Write model card (language: te, base model, dataset, WER metrics)

**Phase 3 done when:**
- [ ] Dataset prepared and cached
- [ ] Training runs without OOM on an A100 40GB
- [ ] WER improves vs baseline (target: >10% relative improvement)
- [ ] Model pushed to HuggingFace Hub

---

### Phase 4 — HuggingFace Hub & demo space (Week 4)
**Goal:** Public model + Gradio demo space.

- Model card complete with: license, language tags, dataset, WER table, usage example
- Create a `demo/` directory with a Gradio app:
  ```
  demo/
  ├── app.py          ← Gradio interface (upload audio file or record)
  ├── requirements.txt
  └── README.md       ← HF Space README with metadata YAML header
  ```
- The Gradio app uses the same bridge logic (no WebSocket, batch mode)
- Deploy to HuggingFace Spaces (free T4 GPU for demos)

**Phase 4 done when:**
- [ ] Model card at `huggingface.co/your-org/voxtral-mini-telugu`
- [ ] HF Space live with working audio upload → Telugu transcript + English translation
- [ ] Space README has hardware tag set to `gpu-t4-small`

---

### Phase 5 — vLLM integration (Week 5)
**Goal:** Replace faster-whisper with vLLM /v1/realtime for low-latency streaming ASR.

**`services/vllm/serve.sh`**
```bash
#!/usr/bin/env bash
vllm serve ${VLLM_ASR_MODEL} \
  --port 8000 \
  --dtype bfloat16 \
  --enforce-eager \
  --max-model-len 4096
```

**`services/bridge/asr/vllm_realtime.py`** *(complete implementation)*
- Connect to `ws://localhost:8000/v1/realtime` (vLLM's OpenAI-compatible Realtime endpoint)
- Protocol:
  1. Send `{"type": "session.update", "session": {"model": model_name}}`
  2. Forward each PCM16 chunk as `{"type": "input_audio_buffer.append", "audio": base64(chunk)}`
  3. Send `{"type": "input_audio_buffer.commit"}` on silence
  4. Receive `transcription.delta` messages, yield text fragments
- The bridge's session.py is unchanged — just swap the backend via config

**Switching backends:**
```bash
# .env
ASR_BACKEND=vllm_realtime
VLLM_ASR_URL=ws://localhost:8000
VLLM_ASR_MODEL=your-org/voxtral-mini-telugu
```

**Latency benchmark:**
- Add `scripts/benchmark_latency.py`
- Measures time from audio chunk sent → first translation delta received
- Compare faster-whisper vs vLLM backends
- Target: <800ms end-to-end with vLLM

**Phase 5 done when:**
- [ ] vLLM serves the fine-tuned model via /v1/realtime
- [ ] Bridge switches to vLLM backend with a single env change
- [ ] Latency benchmark shows <800ms
- [ ] End-to-end demo still works with vLLM backend

---

### Phase 6 — Production deployment (Week 6)
**Goal:** Docker Compose everything. Deployable to a single cloud VM.

**`docker-compose.yml`** (CPU mode — for dev/staging)
```yaml
services:
  bridge:
    build: services/bridge
    env_file: .env
    ports: ["8001:8001"]
    volumes: ["model-cache:/root/.cache/huggingface"]

  frontend:
    build: frontend
    ports: ["3000:3000"]
    environment:
      - VITE_BRIDGE_WS_URL=ws://localhost:8001/ws

  nginx:
    image: nginx:alpine
    ports: ["80:80"]
    volumes: ["./nginx.conf:/etc/nginx/nginx.conf:ro"]
    depends_on: [bridge, frontend]

volumes:
  model-cache:
```

**`docker-compose.gpu.yml`** (GPU override — for production)
```yaml
services:
  vllm:
    build: services/vllm
    deploy:
      resources:
        reservations:
          devices: [{driver: nvidia, capabilities: [gpu]}]
    ports: ["8000:8000"]
    env_file: .env
    volumes: ["model-cache:/root/.cache/huggingface"]

  bridge:
    environment:
      - ASR_BACKEND=vllm_realtime
      - VLLM_ASR_URL=ws://vllm:8000
```

**`nginx.conf`**
- `/` → frontend:3000
- `/ws` → bridge:8001 (WebSocket proxy with upgrade headers)
- `/health` → bridge:8001/health

**`services/bridge/Dockerfile`**
- Python 3.11 slim base
- Install CPU torch + all deps
- `CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]`

**`frontend/Dockerfile`**
- Node 20 alpine
- `npm run build` → serve with `serve` or nginx static

**Phase 6 done when:**
- [ ] `docker compose up` starts all services
- [ ] `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up` starts GPU stack
- [ ] App reachable at `http://localhost`
- [ ] `scripts/test_pipeline.py` passes against the Docker stack

---

## WebSocket message protocol (stable across all phases)

This protocol must not change between phases. The frontend and test scripts rely on it.

### Client → Bridge
| Message type | Payload | Description |
|---|---|---|
| `session.start` | `{}` | Begin a new translation session |
| `audio.chunk` | `{"data": "<base64 PCM16>"}` | One chunk of audio (~4KB) |
| `session.end` | `{}` | Flush buffers and close session |

### Bridge → Client
| Message type | Payload | Description |
|---|---|---|
| `session.ready` | `{"asr_backend": "...", "mt_backend": "..."}` | Backends loaded, ready |
| `transcription.delta` | `{"delta": "...", "is_final": bool}` | Telugu text fragment |
| `translation.delta` | `{"delta": "...", "is_final": bool}` | English text fragment |
| `error` | `{"message": "...", "code": "..."}` | Error (non-fatal unless code starts with FATAL_) |

---

## Model reference

| Stage | Week 1 model | Final model | HuggingFace ID |
|---|---|---|---|
| ASR | whisper-telugu-small | voxtral-mini-4B (fine-tuned) | `vasista22/whisper-telugu-small` → `your-org/voxtral-mini-telugu` |
| MT | indictrans2-indic-en-dist-200M | same (already strong) | `ai4bharat/indictrans2-indic-en-dist-200M` |

---

## Dataset reference

| Dataset | HF identifier | Use |
|---|---|---|
| Google FLEURS Telugu | `google/fleurs`, config `te_in` | ASR fine-tune train/eval |
| Mozilla CommonVoice Telugu | `mozilla-foundation/common_voice_13_0`, lang `te` | ASR fine-tune augmentation |
| BPCC (AI4Bharat) | ai4bharat.iitm.ac.in/datasets/bpcc | MT fine-tune (if needed) |
| Samanantar | `ai4bharat/samanantar`, pair `te-en` | MT fine-tune (if needed) |

---

## Key technical decisions (rationale for Claude Code)

1. **Why cascaded, not end-to-end?** SeamlessM4T only had 466h of Telugu training data vs 800h+ available for the cascaded approach. Cascaded also lets each stage be improved independently.

2. **Why IndicTrans2 for MT?** It's the only open-source model trained on all 22 Indian languages with SOTA quality. The 200M distilled variant is fast enough for real-time use at sentence-level batching.

3. **Why Voxtral Mini 4B for ASR (final state)?** It has native vLLM support including the /v1/realtime WebSocket endpoint, LoRA fine-tuning support, and outperforms Whisper on multilingual benchmarks. The audio tower is causal (not bidirectional like Whisper), enabling true streaming.

4. **Why faster-whisper in Week 1?** Zero GPU requirement, existing Telugu fine-tune available, easy to get running. It's a known-good baseline to validate the rest of the pipeline before investing in training.

5. **Why sentence-boundary buffering?** Word-by-word MT produces poor translations. Waiting for sentence boundaries (punctuation or ~1.5s silence) dramatically improves MT quality with imperceptible UX impact.

6. **Why abstract ASR/MT backends?** So Phase 5 (vLLM swap) requires zero changes to the bridge's WebSocket protocol, session management, sentence buffering, or the frontend. Only the backend class and a config env var change.

---

## Claude Code — start here for Phase 1

1. Create the directory structure (all files, even empty stubs)
2. Implement `services/bridge/` completely (config, ASR, MT, session, main)
3. Implement `frontend/` (hooks, components, App.tsx)
4. Write `scripts/test_pipeline.py` and `scripts/setup_dev.sh`
5. Run `scripts/setup_dev.sh` and verify it completes
6. Run `python scripts/test_pipeline.py` and verify it passes
7. Run bridge + frontend together and verify end-to-end in browser

Do not proceed to Phase 2 until all Phase 1 checkboxes are checked.