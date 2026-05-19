import asyncio

from IndicTransToolkit import IndicProcessor
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
import torch

from .base import MTBackend
from .. import config

DEVICE = "cpu"
BATCH_SIZE = 4


class IndicTrans2Backend(MTBackend):
    def __init__(self):
        self._tokenizer = None
        self._model = None
        self._processor = None

    def load(self):
        self._tokenizer = AutoTokenizer.from_pretrained(
            config.MT_MODEL, trust_remote_code=True
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            config.MT_MODEL, trust_remote_code=True
        ).to(DEVICE)
        self._model.eval()
        self._processor = IndicProcessor(inference=True)

    def _translate_sync(self, text: str) -> str:
        batch = self._processor.preprocess_batch(
            [text],
            src_lang="tel_Telu",
            tgt_lang="eng_Latn",
        )
        inputs = self._tokenizer(
            batch,
            truncation=True,
            padding="longest",
            return_tensors="pt",
            return_attention_mask=True,
        ).to(DEVICE)

        with torch.no_grad():
            output_tokens = self._model.generate(
                **inputs,
                use_cache=True,
                min_length=0,
                max_length=256,
                num_beams=5,
                num_return_sequences=1,
            )

        decoded = self._tokenizer.batch_decode(
            output_tokens, src_lang="tel_Telu", tgt_lang="eng_Latn"
        )
        translated = self._processor.postprocess_batch(decoded, lang="eng_Latn")
        return translated[0] if translated else ""

    async def translate(self, telugu_text: str) -> str:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._translate_sync, telugu_text)
