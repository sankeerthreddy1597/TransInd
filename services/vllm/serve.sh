#!/usr/bin/env bash
# Phase 5+: serve the fine-tuned Voxtral model via vLLM's realtime endpoint
set -euo pipefail

: "${VLLM_ASR_MODEL:?VLLM_ASR_MODEL must be set}"

vllm serve "${VLLM_ASR_MODEL}" \
  --port 8000 \
  --dtype bfloat16 \
  --enforce-eager \
  --max-model-len 4096
