from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.audio_generator import AudioGenerator
from app.application.ports.image_generator import ImageGenerator
from app.application.ports.vocabulary_enricher import VocabularyEnricher
from app.application.word.use_cases.word_content import build_phrase_records, resolve_word_content
from app.core.config import commit_rollback
from app.modules.word.WordRepositoy import WordRepository
from app.modules.word.WordSchema import WordCreate, WordResponse


class CreateWordUseCase:
    def __init__(
        self,
        db: AsyncSession,
        vocabulary_enricher: VocabularyEnricher,
        audio_generator: AudioGenerator,
        image_generator: ImageGenerator,
    ):
        self.db = db
        self.repository = WordRepository(db)
        self.vocabulary_enricher = vocabulary_enricher
        self.audio_generator = audio_generator
        self.image_generator = image_generator

    async def execute(self, create_form: WordCreate):
        requested_word = create_form.english.strip()
        word = await self.repository.get_user_word_by_english(create_form.user_id, requested_word)
        if word:
            return WordResponse(detail="Essa palavra já está na sua lista.")

        # The client's content (the user's own AI) or OpenRouter's (vocabulary-api#29).
        content = resolve_word_content(create_form, self.vocabulary_enricher)
        correct_word = content.english
        spanish = content.spanish

        existing_user_word = await self.repository.get_user_word_by_english(create_form.user_id, correct_word)
        if existing_user_word:
            return WordResponse(detail="Essa palavra já está na sua lista.")

        shareable_word = await self.repository.get_shareable_word_by_english(correct_word)
        if shareable_word:
            if spanish and not shareable_word.spanish:
                await self.repository.fill_missing_spanish(
                    shareable_word,
                    spanish,
                    await self.audio_generator.generate_optional(spanish, "es"),
                )
            await self.repository.ensure_word_category(shareable_word.id, create_form.category_id)
            await self.repository.link_user_word(create_form.user_id, shareable_word.id)
            await self.repository.replace_word_grammar_classes(shareable_word.id, content.grammar_class_slugs)
            await commit_rollback(self.db)
            return WordResponse(detail="Palavra criada com sucesso.")

        image_key = await self.image_generator.generate(correct_word)
        audio_key = await self.audio_generator.generate(correct_word)
        spanish_audio_key = await self.audio_generator.generate_optional(spanish, "es")

        word = await self.repository.create_word(
            english=correct_word,
            portuguese=content.portuguese,
            image_key=image_key,
            audio_key=audio_key,
            category_id=create_form.category_id,
            owner_user_id=None,
            spanish=spanish,
            spanish_audio_key=spanish_audio_key,
        )

        await self.repository.replace_phrases(
            word.id,
            await build_phrase_records(content.sentences, self.audio_generator),
        )
        await self.repository.link_user_word(create_form.user_id, word.id)
        await self.repository.replace_word_grammar_classes(word.id, content.grammar_class_slugs)
        await commit_rollback(self.db)
        await self.db.refresh(word)

        return WordResponse(detail="Palavra criada com sucesso.")
