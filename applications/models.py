from enum import StrEnum
from pydantic import BaseModel, ConfigDict


class Status(StrEnum):
    DISCOVERED = "DISCOVERED"
    SHORTLISTED = "SHORTLISTED"
    CV_GENERATED = "CV_GENERATED"
    READY_TO_APPLY = "READY_TO_APPLY"
    APPLIED = "APPLIED"
    INTERVIEW = "INTERVIEW"
    REJECTED = "REJECTED"


class Answer(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1, extra="forbid")
    question_text: str
    answer_text: str
    category: str


class Match(Answer):
    similarity: float
