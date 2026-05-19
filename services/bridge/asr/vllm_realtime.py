import base64
import json
from collections.abc import AsyncGenerator

import websockets

from .base import ASRBackend
from .. import config


class VllmRealtimeBackend(ASRBackend):
    def load(self):
        pass  # connection is per-stream

    async def transcribe_stream(
        self, audio_chunks: AsyncGenerator[bytes, None]
    ) -> AsyncGenerator[str, None]:
        url = f"{config.VLLM_ASR_URL}"
        async with websockets.connect(url) as ws:
            await ws.send(json.dumps({
                "type": "session.update",
                "session": {"model": config.ASR_MODEL},
            }))

            async for chunk in audio_chunks:
                await ws.send(json.dumps({
                    "type": "input_audio_buffer.append",
                    "audio": base64.b64encode(chunk).decode(),
                }))

            await ws.send(json.dumps({"type": "input_audio_buffer.commit"}))

            async for raw in ws:
                msg = json.loads(raw)
                if msg.get("type") == "transcription.delta":
                    text = msg.get("delta", "").strip()
                    if text:
                        yield text
                elif msg.get("type") in ("session.closed", "error"):
                    break
