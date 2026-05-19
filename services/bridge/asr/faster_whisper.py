import asyncio
import numpy as np
from collections.abc import AsyncGenerator
from typing import Optional

from faster_whisper import WhisperModel

from .base import ASRBackend
from .. import config

SAMPLE_RATE = 16000
WINDOW_S = 4  # transcribe every 4 seconds of accumulated audio
WINDOW_BYTES = SAMPLE_RATE * WINDOW_S * 2  # PCM16 = 2 bytes/sample


class FasterWhisperBackend(ASRBackend):
    def __init__(self):
        self._model: Optional[WhisperModel] = None

    def load(self):
        self._model = WhisperModel(
            config.ASR_CT2_MODEL_PATH, device="cpu", compute_type="int8"
        )

    async def transcribe_stream(
        self, audio_chunks: AsyncGenerator[bytes, None]
    ) -> AsyncGenerator[str, None]:
        pending = bytearray()

        async for chunk in audio_chunks:
            pending.extend(chunk)

            # Transcribe whenever we've accumulated a full window
            if len(pending) >= WINDOW_BYTES:
                text = await self._transcribe(bytes(pending))
                pending.clear()
                if text:
                    yield text

        # Transcribe any tail audio left after session.end
        if pending:
            text = await self._transcribe(bytes(pending))
            if text:
                yield text

    async def _transcribe(self, pcm16_bytes: bytes) -> str:
        pcm16 = np.frombuffer(pcm16_bytes, dtype=np.int16)
        audio_f32 = pcm16.astype(np.float32) / 32768.0

        loop = asyncio.get_running_loop()
        segments, _ = await loop.run_in_executor(
            None,
            lambda: self._model.transcribe(audio_f32, language="te", beam_size=5),
        )

        parts = [seg.text.strip() for seg in segments if seg.text.strip()]
        return " ".join(parts)
