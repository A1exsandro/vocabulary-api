from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class WordPhraseInput(BaseModel):
    """A phrase written by the client, for example from the user's own AI (vocabulary-api#29)."""

    english: str
    portuguese: str | None = None
    spanish: str | None = None


class WordCreate(BaseModel):
    english: str
    # Sent together with the phrases when the client brings the content, for
    # example from the user's own AI: the API then saves it as sent and does not
    # call OpenRouter. Left out: OpenRouter enriches the word, as before.
    portuguese: str | None = None
    phrases: list[WordPhraseInput] = Field(default_factory=list)
    spanish: str | None = None
    user_id: str
    category_id: str
    grammar_class_slugs: list[str] = Field(default_factory=list)
    use_ai_grammar_classification: bool = False


class WordUpdate(BaseModel):
    english: str
    # As in WordCreate: with Portuguese the content is saved as sent.
    portuguese: str | None = None
    phrases: list[WordPhraseInput] = Field(default_factory=list)
    # Left out: the AI Spanish, or else the stored one. Null or blank: it is cleared.
    spanish: str | None = None
    user_id: str
    category_id: UUID
    grammar_class_slugs: list[str] = Field(default_factory=list)
    use_ai_grammar_classification: bool = False


class WordDelete(BaseModel):
    user_id: str


class WordResponse(BaseModel):
    detail: str


class PhraseImportItem(BaseModel):
    english: str
    portuguese: str
    spanish: str | None = None


class WordImportItem(BaseModel):
    english: str
    portuguese: str
    spanish: str | None = None
    sentences: list[PhraseImportItem] = Field(default_factory=list)


class WordImportRequest(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    user_id: str
    category_id: UUID
    mode: Literal["skip", "update", "error"] = "skip"
    items: list[WordImportItem]


class WordImportError(BaseModel):
    index: int
    english: str
    reason: str


class WordImportResponse(BaseModel):
    total: int
    created: int
    linked: int
    updated: int
    skipped: int
    failed: int
    errors: list[WordImportError] = Field(default_factory=list)
