"""Spanish as a second study language (vocabulary-api#8)."""

import asyncio
import unittest
from unittest import mock

from app.application.ports.audio_generator import AudioGenerator
from app.core.config import SPANISH_COLUMNS_SQL
from app.core.text_normalization import clean_optional, keep_or_replace
from app.modules.text.TextModel import TextEntry
from app.modules.text.TextSchema import TextUpdate
from app.modules.word.WordModel import Phrase, Word
from app.modules.word.WordSchema import WordImportItem, WordUpdate
from app.services import audio_service


class FakeAudioGenerator(AudioGenerator):
    def __init__(self):
        self.calls = []

    async def generate(self, text, language="en"):
        self.calls.append((text, language))
        return f"{language}-{text}.mp3"


class SpanishSchemaTest(unittest.TestCase):
    def test_models_have_the_mobile_column_and_the_audio_key(self):
        for model in (Word, Phrase, TextEntry):
            columns = model.__table__.columns
            self.assertIn("spanish", columns, model.__name__)
            self.assertIn("spanish_audio_key", columns, model.__name__)
            self.assertTrue(columns["spanish"].nullable)
            self.assertTrue(columns["spanish_audio_key"].nullable)

    def test_migration_adds_nullable_columns_idempotently(self):
        self.assertEqual(len(SPANISH_COLUMNS_SQL), 6)
        for table in ("words", "phrases", "texts"):
            for column in ("spanish", "spanish_audio_key"):
                self.assertIn(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} VARCHAR", SPANISH_COLUMNS_SQL)
        for statement in SPANISH_COLUMNS_SQL:
            self.assertNotIn("NOT NULL", statement)


class OptionalFieldTest(unittest.TestCase):
    def test_clean_optional(self):
        self.assertEqual(clean_optional("  hola "), "hola")
        self.assertIsNone(clean_optional("   "))
        self.assertIsNone(clean_optional(None))

    def test_edit_without_the_field_keeps_the_stored_value(self):
        word = WordUpdate(english="hello", user_id="u", category_id="00000000-0000-0000-0000-000000000001")
        text = TextUpdate(english="Hi", portuguese="Oi", user_id="u")
        item = WordImportItem(english="hello", portuguese="olá")
        for payload in (word, text, item):
            self.assertNotIn("spanish", payload.model_fields_set)
            self.assertEqual(keep_or_replace("spanish" in payload.model_fields_set, payload.spanish, "hola"), "hola")

    def test_edit_with_the_field_replaces_or_clears_it(self):
        self.assertEqual(keep_or_replace(True, " buenas ", "hola"), "buenas")
        self.assertIsNone(keep_or_replace(True, None, "hola"))
        self.assertIsNone(keep_or_replace(True, "  ", "hola"))


class SpanishAudioTest(unittest.TestCase):
    def test_no_audio_without_spanish(self):
        generator = FakeAudioGenerator()
        self.assertIsNone(asyncio.run(generator.generate_optional(None, "es")))
        self.assertIsNone(asyncio.run(generator.generate_optional("", "es")))
        self.assertEqual(generator.calls, [])

    def test_audio_in_spanish(self):
        generator = FakeAudioGenerator()
        self.assertEqual(asyncio.run(generator.generate_optional("hola", "es")), "es-hola.mp3")

    def test_edit_keeps_the_audio_of_an_unchanged_text(self):
        generator = FakeAudioGenerator()
        self.assertEqual(asyncio.run(generator.keep_or_generate("hola", "es", "hola", "old.mp3")), "old.mp3")
        self.assertEqual(generator.calls, [])
        self.assertEqual(asyncio.run(generator.keep_or_generate("buenas", "es", "hola", "old.mp3")), "es-buenas.mp3")
        self.assertEqual(asyncio.run(generator.keep_or_generate("hola", "es", "hola", None)), "es-hola.mp3")
        self.assertIsNone(asyncio.run(generator.keep_or_generate(None, "es", "hola", "old.mp3")))

    def test_gtts_voice_per_language(self):
        for language, voice in (("en", {"lang": "en", "tld": "com"}), ("es", {"lang": "es", "tld": "es"})):
            with (
                mock.patch.object(audio_service, "S3_AUDIO_BUCKET_NAME", "bucket"),
                mock.patch.object(audio_service, "gTTS") as gtts,
                mock.patch.object(audio_service, "s3_client"),
            ):
                key = asyncio.run(audio_service.AudioService.generate("hola", language))
            gtts.assert_called_once_with(text="hola", **voice)
            self.assertTrue(key.endswith(".mp3"))


if __name__ == "__main__":
    unittest.main()
