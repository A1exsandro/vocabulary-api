from abc import ABC, abstractmethod
from typing import Literal

# The languages audio is spoken in: English (US) and Spanish (Spain).
AudioLanguage = Literal["en", "es"]


class AudioGenerator(ABC):
    @abstractmethod
    async def generate(self, text: str, language: AudioLanguage = "en") -> str | None:
        raise NotImplementedError

    async def generate_optional(self, text: str | None, language: AudioLanguage) -> str | None:
        """Audio for an optional text, such as the Spanish one: none when the text is empty."""
        if not text:
            return None
        return await self.generate(text, language)

    async def keep_or_generate(
        self,
        text: str | None,
        language: AudioLanguage,
        current_text: str | None,
        current_key: str | None,
    ) -> str | None:
        """On edit, keeps the stored audio while its text is unchanged, so it is not generated again."""
        if text and text == current_text and current_key:
            return current_key
        return await self.generate_optional(text, language)
