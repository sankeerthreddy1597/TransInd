import asyncio
import logging
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .asr.base import ASRBackend
from .mt.base import MTBackend
from .session import TranslationSession

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="TransInd Bridge")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Singletons — loaded once at startup
_asr: Optional[ASRBackend] = None
_mt: Optional[MTBackend] = None
_asr_ready = False
_mt_ready = False


@app.on_event("startup")
async def startup():
    global _asr, _mt, _asr_ready, _mt_ready

    loop = asyncio.get_running_loop()

    # ASR backend
    if config.ASR_BACKEND == "faster_whisper":
        from .asr.faster_whisper import FasterWhisperBackend
        _asr = FasterWhisperBackend()
    elif config.ASR_BACKEND == "vllm_realtime":
        from .asr.vllm_realtime import VllmRealtimeBackend
        _asr = VllmRealtimeBackend()
    else:
        raise ValueError(f"Unknown ASR_BACKEND: {config.ASR_BACKEND}")

    logger.info("Loading ASR model %s ...", config.ASR_MODEL)
    await loop.run_in_executor(None, _asr.load)
    _asr_ready = True
    logger.info("ASR ready")

    # MT backend
    if config.MT_BACKEND == "indictrans2":
        from .mt.indictrans2 import IndicTrans2Backend
        _mt = IndicTrans2Backend()
    elif config.MT_BACKEND == "vllm_mt":
        from .mt.vllm_mt import VllmMTBackend
        _mt = VllmMTBackend()
    else:
        raise ValueError(f"Unknown MT_BACKEND: {config.MT_BACKEND}")

    logger.info("Loading MT model %s ...", config.MT_MODEL)
    await loop.run_in_executor(None, _mt.load)
    _mt_ready = True
    logger.info("MT ready")


@app.get("/health")
async def health():
    return {"asr_ready": _asr_ready, "mt_ready": _mt_ready}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    session: Optional[TranslationSession] = None
    session_task: Optional[asyncio.Task] = None

    try:
        await ws.send_json({
            "type": "session.ready",
            "asr_backend": config.ASR_BACKEND,
            "mt_backend": config.MT_BACKEND,
        })

        async for msg in ws.iter_json():
            msg_type = msg.get("type")

            if msg_type == "session.start":
                if not (_asr_ready and _mt_ready):
                    await ws.send_json({
                        "type": "error",
                        "message": "Models not ready yet",
                        "code": "MODELS_NOT_READY",
                    })
                    continue
                session = TranslationSession(ws, _asr, _mt)
                session_task = asyncio.create_task(session.run())

            elif msg_type == "audio.chunk":
                if session:
                    await session.handle_audio_chunk(msg["data"])

            elif msg_type == "session.end":
                if session:
                    await session.end()
                    if session_task:
                        await session_task
                    session = None
                    session_task = None

    except WebSocketDisconnect:
        pass
    finally:
        if session:
            await session.end()
        if session_task and not session_task.done():
            session_task.cancel()
