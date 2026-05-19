from abc import ABC, abstractmethod


class MTBackend(ABC):
    @abstractmethod
    async def translate(self, telugu_text: str) -> str:
        """Translate a Telugu sentence/clause to English."""
        ...
