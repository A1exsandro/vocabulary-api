from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TextGenerateRequest(BaseModel):
    user_id: str
    topic: str


class TextManualCreate(BaseModel):
    user_id: str
    english: str
    portuguese: str
    spanish: str | None = None


class TextUpdate(BaseModel):
    user_id: str
    english: str
    portuguese: str
    # Left out: the stored Spanish stays. Null or blank: it is cleared.
    spanish: str | None = None


class TextDelete(BaseModel):
    user_id: str


class TextResponse(BaseModel):
    detail: str


class TextListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    userId: str
    english: str
    portuguese: str
    spanish: str | None = None
    audioUrl: str | None = None
    spanishAudioUrl: str | None = None
