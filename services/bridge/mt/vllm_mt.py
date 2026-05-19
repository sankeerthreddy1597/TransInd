from .base import MTBackend


class VllmMTBackend(MTBackend):
    def load(self):
        raise NotImplementedError("vLLM MT backend not yet implemented (Phase 5+)")

    async def translate(self, telugu_text: str) -> str:
        raise NotImplementedError("vLLM MT backend not yet implemented (Phase 5+)")
