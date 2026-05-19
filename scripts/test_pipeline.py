#!/usr/bin/env python3
"""
Smoke test: loads a sample Telugu .wav, pushes it through the bridge WebSocket,
and asserts that both a Telugu transcript and English translation are returned.

Usage:
    python scripts/test_pipeline.py [--wav path/to/file.wav] [--url ws://localhost:8001/ws]
"""

import argparse
import asyncio
import base64
import json
import sys
import wave
from pathlib import Path

import websockets

SAMPLE_WAV = Path(__file__).parent / "samples" / "telugu_sample.wav"
DEFAULT_URL = "ws://localhost:8001/ws"
CHUNK_BYTES = 8192  # ~256ms at 16kHz PCM16


def load_wav_as_pcm16(path: Path) -> bytes:
    with wave.open(str(path), "rb") as wf:
        assert wf.getnchannels() == 1, "Expected mono audio"
        assert wf.getsampwidth() == 2, "Expected 16-bit PCM"
        return wf.readframes(wf.getnframes())


async def run_test(wav_path: Path, ws_url: str):
    print(f"Loading audio: {wav_path}")
    pcm_data = load_wav_as_pcm16(wav_path)
    print(f"  {len(pcm_data)} bytes ({len(pcm_data) / 32000:.1f}s at 16kHz)")

    print(f"Connecting to bridge: {ws_url}")
    async with websockets.connect(ws_url, open_timeout=30) as ws:
        # Wait for session.ready
        raw = await asyncio.wait_for(ws.recv(), timeout=120)
        msg = json.loads(raw)
        assert msg["type"] == "session.ready", f"Unexpected first message: {msg}"
        print(f"  Bridge ready — ASR: {msg['asr_backend']}, MT: {msg['mt_backend']}")

        # Start session
        await ws.send(json.dumps({"type": "session.start"}))

        # Stream audio in chunks
        for offset in range(0, len(pcm_data), CHUNK_BYTES):
            chunk = pcm_data[offset : offset + CHUNK_BYTES]
            b64 = base64.b64encode(chunk).decode()
            await ws.send(json.dumps({"type": "audio.chunk", "data": b64}))

        await ws.send(json.dumps({"type": "session.end"}))

        # Collect responses
        telugu_parts = []
        english_parts = []

        try:
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=120)
                msg = json.loads(raw)

                if msg["type"] == "transcription.delta":
                    telugu_parts.append(msg["delta"])
                    print(f"  Telugu: {msg['delta']}")
                elif msg["type"] == "translation.delta":
                    english_parts.append(msg["delta"])
                    print(f"  English: {msg['delta']}")
                    if msg.get("is_final"):
                        break
                elif msg["type"] == "error":
                    print(f"  ERROR: {msg['message']}", file=sys.stderr)
                    if msg.get("code", "").startswith("FATAL_"):
                        sys.exit(1)
        except asyncio.TimeoutError:
            pass  # session ended or bridge went quiet

    telugu = " ".join(telugu_parts).strip()
    english = " ".join(english_parts).strip()

    print("\n=== Results ===")
    print(f"Telugu:  {telugu or '(empty)'}")
    print(f"English: {english or '(empty)'}")

    assert telugu, "FAIL: Telugu transcript is empty"
    assert english, "FAIL: English translation is empty"
    print("\nPASS")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wav", type=Path, default=SAMPLE_WAV)
    parser.add_argument("--url", default=DEFAULT_URL)
    args = parser.parse_args()

    if not args.wav.exists():
        print(f"Sample WAV not found: {args.wav}", file=sys.stderr)
        print("Place a mono 16kHz 16-bit PCM WAV at scripts/samples/telugu_sample.wav", file=sys.stderr)
        sys.exit(1)

    asyncio.run(run_test(args.wav, args.url))


if __name__ == "__main__":
    main()
