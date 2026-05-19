#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=== TransInd dev setup ==="

# Require Python 3.11+
echo "--- Checking Python version ---"
PYTHON=$(command -v python3.11 || command -v python3 || echo "")
if [ -z "$PYTHON" ]; then
  echo "ERROR: python3.11 not found. Install via: brew install python@3.11 or pyenv install 3.11.9" >&2
  exit 1
fi
PY_VERSION=$("$PYTHON" -c 'import sys; print(sys.version_info[:2])')
if "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'; then
  echo "  Using $PYTHON ($PY_VERSION)"
else
  echo "ERROR: Python 3.10+ required, got $PY_VERSION from $PYTHON" >&2
  echo "  Run: pyenv install 3.11.9 && pyenv local 3.11.9" >&2
  exit 1
fi

# Python venv
echo "--- Creating Python virtual environment ---"
"$PYTHON" -m venv .venv
source .venv/bin/activate

echo "--- Installing CPU PyTorch ---"
pip install --quiet torch --index-url https://download.pytorch.org/whl/cpu

echo "--- Installing bridge dependencies ---"
pip install --quiet -r services/bridge/requirements.txt

echo "--- Installing IndicTransToolkit ---"
pip install --quiet git+https://github.com/VarunGumma/IndicTransToolkit

echo "--- Converting ASR model to CTranslate2 format (vasista22/whisper-telugu-small) ---"
CT2_DIR="$HOME/.cache/transind/whisper-telugu-small-ct2"
if [ -f "$CT2_DIR/model.bin" ]; then
  echo "  Already converted at $CT2_DIR, skipping."
else
  ct2-transformers-converter \
    --model vasista22/whisper-telugu-small \
    --output_dir "$CT2_DIR" \
    --quantization int8 \
    --force
  echo "  Conversion complete: $CT2_DIR"
fi

echo "--- Pre-downloading MT model (ai4bharat/indictrans2-indic-en-dist-200M) ---"
python -c "
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
m = 'ai4bharat/indictrans2-indic-en-dist-200M'
AutoTokenizer.from_pretrained(m, trust_remote_code=True)
AutoModelForSeq2SeqLM.from_pretrained(m, trust_remote_code=True)
print('MT model cached.')
"

echo "--- Installing frontend dependencies ---"
cd frontend && npm install && cd ..

echo "--- Creating sample WAV for smoke test ---"
python scripts/create_sample.py

echo ""
echo "=== Setup complete ==="
echo ""
echo "To start the bridge:"
echo "  source .venv/bin/activate"
echo "  uvicorn services.bridge.main:app --port 8001 --reload"
echo ""
echo "To start the frontend (separate terminal):"
echo "  cd frontend && npm run dev"
echo ""
echo "To run the smoke test (bridge must be running):"
echo "  source .venv/bin/activate"
echo "  python scripts/test_pipeline.py"
