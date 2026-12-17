from app.application.ports.audio_generator import AudioGenerator, AudioLanguage
from app.services.audio_service import AudioService


class GttsAudioGenerator(AudioGenerator):
    async def generate(self, text: str, language: AudioLanguage = "en") -> str | None:
        return await AudioService.generate(text, language)
