"""Where a word's content comes from (vocabulary-api#29).

The client may bring it, for example from the user's own AI as mobile does:
then it is saved as sent and OpenRouter is not called. Otherwise OpenRouter
corrects the word and writes its translations and phrases, as before.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.application.ports.audio_generator import AudioGenerator
from app.application.ports.vocabulary_enricher import VocabularyEnricher
from app.application.word.use_cases.sentence_payload import normalize_sentences
from app.core.grammar_class_data import GRAMMAR_CLASS_SLUGS
from app.core.text_normalization import clean_optional, to_title_label
from app.modules.word.WordSchema import WordCreate, WordUpdate


@dataclass
class WordContent:
    english: str
    portuguese: str | None
    spanish: str | None
    # True when the client sent `spanish`: it wins, even blank, which clears it.
    spanish_sent: bool
    sentences: list[dict[str, str | None]]
    grammar_class_slugs: list[str]
    from_client: bool


def has_client_content(form: WordCreate | WordUpdate) -> bool:
    return bool(clean_optional(form.portuguese))


def resolve_word_content(form: WordCreate | WordUpdate, enricher: VocabularyEnricher) -> WordContent:
    spanish_sent = "spanish" in form.model_fields_set
    client_spanish = clean_optional(form.spanish)

    if has_client_content(form):
        sentences = [
            {
                "english": phrase.english.strip(),
                "portuguese": clean_optional(phrase.portuguese),
                "spanish": clean_optional(phrase.spanish),
            }
            for phrase in form.phrases
            if phrase.english.strip()
        ]
        return WordContent(
            english=to_title_label(form.english),
            portuguese=clean_optional(form.portuguese),
            spanish=client_spanish,
            spanish_sent=spanish_sent,
            sentences=sentences,
            grammar_class_slugs=form.grammar_class_slugs,
            from_client=True,
        )

    data = enricher.enrich(form.english.strip())
    return WordContent(
        english=to_title_label(data["correct_word"]),
        portuguese=data["translation"],
        spanish=client_spanish if spanish_sent else clean_optional(_text(data.get("spanish"))),
        spanish_sent=spanish_sent,
        sentences=normalize_sentences(data.get("sentences")),
        grammar_class_slugs=_grammar_class_slugs(data, form),
        from_client=False,
    )


def _text(value) -> str | None:
    return value if isinstance(value, str) else None


def _grammar_class_slugs(data: dict, form: WordCreate | WordUpdate) -> list[str]:
    if not form.use_ai_grammar_classification:
        return form.grammar_class_slugs

    grammar_class_slug = (_text(data.get("grammar_class_slug")) or "").strip().lower()
    return [grammar_class_slug] if grammar_class_slug in GRAMMAR_CLASS_SLUGS else []


async def build_phrase_records(sentences: list[dict[str, str | None]], audio_generator: AudioGenerator) -> list[dict]:
    """Phrase rows with their English and Spanish audio."""
    records = []
    for sentence in sentences:
        records.append(
            {
                "text": sentence["english"],
                "translation": sentence.get("portuguese"),
                "spanish": sentence.get("spanish"),
                "audio_key": await audio_generator.generate(sentence["english"]),
                "spanish_audio_key": await audio_generator.generate_optional(sentence.get("spanish"), "es"),
            }
        )
    return records
