import os

ASR_BACKEND: str = os.getenv("ASR_BACKEND", "faster_whisper")
ASR_MODEL: str = os.getenv("ASR_MODEL", "vasista22/whisper-telugu-small")
# Local path to CTranslate2-converted ASR model (set by setup_dev.sh after conversion)
ASR_CT2_MODEL_PATH: str = os.getenv(
    "ASR_CT2_MODEL_PATH",
    os.path.expanduser("~/.cache/transind/whisper-telugu-small-ct2"),
)
MT_BACKEND: str = os.getenv("MT_BACKEND", "indictrans2")
MT_MODEL: str = os.getenv("MT_MODEL", "ai4bharat/indictrans2-indic-en-dist-200M")
BRIDGE_PORT: int = int(os.getenv("BRIDGE_PORT", "8001"))
VLLM_ASR_URL: str = os.getenv("VLLM_ASR_URL", "ws://localhost:8000/v1/realtime")
SENTENCE_BUFFER_MS: int = int(os.getenv("SENTENCE_BUFFER_MS", "1500"))
