from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator


class ASRBackend(ABC):
    @abstractmethod
    async def transcribe_stream(
        self, audio_chunks: AsyncGenerator[bytes, None]
    ) -> AsyncGenerator[str, None]:
        """Yield Telugu text fragments as they are transcribed."""
        ...
