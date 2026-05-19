import asyncio
import base64
import time
from collections.abc import AsyncGenerator
from typing import Optional

from fastapi import WebSocket

from .asr.base import ASRBackend
from .mt.base import MTBackend
from . import config

SENTENCE_ENDINGS = {'.', '?', '!', '।'}


class TranslationSession:
    def __init__(self, ws: WebSocket, asr: ASRBackend, mt: MTBackend):
        self._ws = ws
        self._asr = asr
        self._mt = mt
        self._audio_queue: asyncio.Queue[Optional[bytes]] = asyncio.Queue()
        self._telugu_buffer: list[str] = []
        self._last_fragment_time: float = 0.0

    async def handle_audio_chunk(self, data_b64: str):
        raw = base64.b64decode(data_b64)
        await self._audio_queue.put(raw)

    async def end(self):
        await self._audio_queue.put(None)  # sentinel

    async def run(self):
        silence_ms = config.SENTENCE_BUFFER_MS / 1000.0

        # Background task: flush to MT after silence_ms of no new fragments
        async def silence_flusher():
            while True:
                await asyncio.sleep(silence_ms)
                if (
                    self._telugu_buffer
                    and self._last_fragment_time > 0
                    and (time.monotonic() - self._last_fragment_time) >= silence_ms
                ):
                    await self._flush_translation(is_final=False)

        flusher = asyncio.create_task(silence_flusher())

        try:
            async for telugu_fragment in self._asr.transcribe_stream(
                self._drain_audio()
            ):
                self._telugu_buffer.append(telugu_fragment)
                self._last_fragment_time = time.monotonic()

                await self._ws.send_json({
                    "type": "transcription.delta",
                    "delta": telugu_fragment,
                    "is_final": False,
                })

                # Flush immediately on sentence boundary
                if self._should_flush(telugu_fragment):
                    await self._flush_translation(is_final=False)

            # Session ended — flush any remaining text
            if self._telugu_buffer:
                await self._flush_translation(is_final=True)

        except Exception as exc:
            await self._ws.send_json({
                "type": "error",
                "message": str(exc),
                "code": "FATAL_SESSION_ERROR",
            })
        finally:
            flusher.cancel()

    async def _drain_audio(self) -> AsyncGenerator[bytes, None]:
        """Yield PCM16 chunks from the queue until the sentinel (None)."""
        while True:
            chunk = await self._audio_queue.get()
            if chunk is None:
                return
            yield chunk

    def _should_flush(self, fragment: str) -> bool:
        return any(fragment.rstrip().endswith(ch) for ch in SENTENCE_ENDINGS)

    async def _flush_translation(self, is_final: bool):
        if not self._telugu_buffer:
            return
        text = " ".join(self._telugu_buffer).strip()
        self._telugu_buffer.clear()

        try:
            english = await self._mt.translate(text)
        except Exception as exc:
            await self._ws.send_json({
                "type": "error",
                "message": f"MT error: {exc}",
                "code": "MT_ERROR",
            })
            return

        if english:
            await self._ws.send_json({
                "type": "translation.delta",
                "delta": english,
                "is_final": is_final,
            })
