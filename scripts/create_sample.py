#!/usr/bin/env python3
"""
Generate a synthetic 3-second silent WAV at 16kHz mono PCM16 for smoke testing.
Replace scripts/samples/telugu_sample.wav with a real Telugu audio file before
running meaningful tests.
"""
import struct
import wave
from pathlib import Path

OUT = Path(__file__).parent / "samples" / "telugu_sample.wav"
OUT.parent.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 16000
DURATION_S = 3
N_SAMPLES = SAMPLE_RATE * DURATION_S

with wave.open(str(OUT), "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    # Write 3 seconds of silence (zeros)
    wf.writeframes(b"\x00\x00" * N_SAMPLES)

print(f"Created {OUT} ({DURATION_S}s silent placeholder)")
print("Replace with a real Telugu audio file for meaningful tests.")
