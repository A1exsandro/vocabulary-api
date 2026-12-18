"""The user's own AI next to OpenRouter, and Spanish from OpenRouter (vocabulary-api#29)."""

import asyncio
import unittest

from app.application.ports.audio_generator import AudioGenerator
from app.application.ports.vocabulary_enricher import VocabularyEnricher
from app.application.word.use_cases.sentence_payload import normalize_sentences
from app.application.word.use_cases.word_content import build_phrase_records, resolve_word_content
from app.integrations.openrouter_client import build_sentences_prompt
from app.modules.word.WordSchema import WordCreate, WordUpdate

CATEGORY = "00000000-0000-0000-0000-000000000001"


class FakeEnricher(VocabularyEnricher):
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def enrich(self, text):
        self.calls.append(text)
        return self.answer


class FakeAudio(AudioGenerator):
    async def generate(self, text, language="en"):
        return f"{language}:{text}"


AI_ANSWER = {
    "correct_word": "run",
    "translation": "correr",
    "spanish": "correr ",
    "grammar_class_slug": "verbos",
    "sentences": [{"english": "I run.", "portuguese": "Eu corro.", "spanish": "Yo corro."}],
}


class ClientContentTest(unittest.TestCase):
    def test_client_content_is_saved_as_sent_without_openrouter(self):
        enricher = FakeEnricher(AI_ANSWER)
        form = WordCreate(
            english="  big  apple ",
            portuguese=" maçã grande ",
            spanish="manzana grande",
            phrases=[
                {"english": " A big apple. ", "portuguese": "Uma maçã grande.", "spanish": " "},
                {"english": "  "},
            ],
            grammar_class_slugs=["substantivos"],
            use_ai_grammar_classification=True,
            user_id="u",
            category_id=CATEGORY,
        )
        content = resolve_word_content(form, enricher)
        self.assertEqual(enricher.calls, [])
        self.assertTrue(content.from_client)
        self.assertEqual(content.english, "Big Apple")
        self.assertEqual(content.portuguese, "maçã grande")
        self.assertEqual(content.spanish, "manzana grande")
        self.assertEqual(
            content.sentences,
            [{"english": "A big apple.", "portuguese": "Uma maçã grande.", "spanish": None}],
        )
        self.assertEqual(content.grammar_class_slugs, ["substantivos"])

    def test_without_portuguese_openrouter_enriches_as_before(self):
        enricher = FakeEnricher(AI_ANSWER)
        form = WordCreate(english="runn", user_id="u", category_id=CATEGORY, use_ai_grammar_classification=True)
        content = resolve_word_content(form, enricher)
        self.assertEqual(enricher.calls, ["runn"])
        self.assertFalse(content.from_client)
        self.assertEqual(content.english, "Run")
        self.assertEqual(content.portuguese, "correr")
        self.assertEqual(content.spanish, "correr")
        self.assertFalse(content.spanish_sent)
        self.assertEqual(content.sentences[0]["spanish"], "Yo corro.")
        self.assertEqual(content.grammar_class_slugs, ["verbos"])


class SpanishFromOpenRouterTest(unittest.TestCase):
    def test_client_spanish_wins_over_the_ai_one(self):
        form = WordUpdate(english="run", spanish="trotar", user_id="u", category_id=CATEGORY)
        self.assertEqual(resolve_word_content(form, FakeEnricher(AI_ANSWER)).spanish, "trotar")

    def test_blank_client_spanish_clears_it(self):
        form = WordUpdate(english="run", spanish="", user_id="u", category_id=CATEGORY)
        content = resolve_word_content(form, FakeEnricher(AI_ANSWER))
        self.assertIsNone(content.spanish)
        self.assertTrue(content.spanish_sent)

    def test_an_answer_without_spanish_still_works(self):
        answer = {"correct_word": "run", "translation": "correr", "sentences": [{"english": "I run.", "portuguese": "Eu corro."}]}
        form = WordCreate(english="run", user_id="u", category_id=CATEGORY)
        content = resolve_word_content(form, FakeEnricher(answer))
        self.assertIsNone(content.spanish)
        self.assertIsNone(content.sentences[0]["spanish"])

    def test_a_non_text_spanish_is_ignored(self):
        answer = dict(AI_ANSWER, spanish=["correr"])
        form = WordCreate(english="run", user_id="u", category_id=CATEGORY)
        self.assertIsNone(resolve_word_content(form, FakeEnricher(answer)).spanish)

    def test_normalize_sentences_keeps_spanish(self):
        self.assertEqual(
            normalize_sentences([{"english": " Hi ", "portuguese": "Oi", "spanish": " Hola "}, "Bye"]),
            [
                {"english": "Hi", "portuguese": "Oi", "spanish": "Hola"},
                {"english": "Bye", "portuguese": None, "spanish": None},
            ],
        )

    def test_the_prompt_asks_for_spanish(self):
        prompt = build_sentences_prompt("run")
        self.assertIn('"spanish": ""', prompt)
        self.assertIn("Spanish (Spain)", prompt)

    def test_phrase_records_get_spanish_audio_only_with_spanish(self):
        records = asyncio.run(
            build_phrase_records(
                [
                    {"english": "I run.", "portuguese": "Eu corro.", "spanish": "Yo corro."},
                    {"english": "Run!", "portuguese": "Corra!", "spanish": None},
                ],
                FakeAudio(),
            )
        )
        self.assertEqual(records[0]["spanish_audio_key"], "es:Yo corro.")
        self.assertEqual(records[0]["audio_key"], "en:I run.")
        self.assertIsNone(records[1]["spanish_audio_key"])


if __name__ == "__main__":
    unittest.main()
