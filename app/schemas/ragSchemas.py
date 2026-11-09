from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class RagQuestionBody(BaseModel):
    # strip first, so "   " is empty too and gets a 422
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1)

class RagSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int
    sourceId: str
    title: str
    preview: str

class RagResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    answer: str
    sources: list[RagSourceResponse]
    modelSeconds: float
    totalSeconds: float

class RagJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    jobId: str
    status: Literal["loading", "done", "failed"]
    question: str
    # only set when status is done
    result: RagResultResponse | None = None
    # only set when status is failed
    error: str | None = None
