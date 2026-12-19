from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CourseRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    topic: str = Field(min_length=3, max_length=200)
    weeks: int = Field(ge=1, le=52)
    weekly_hours: float = Field(gt=0, le=80)
    level: Literal["beginner", "intermediate", "advanced"] = "beginner"


class WeekOutline(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    week_number: int = Field(ge=1, le=52)
    theme: str = Field(min_length=8, max_length=160)
    key_concepts: list[str] = Field(min_length=3, max_length=5)
    lesson_summary: str = Field(min_length=30, max_length=1200)
    learning_objectives: list[str] = Field(min_length=2, max_length=4)
    review_questions: list[str] = Field(min_length=2, max_length=4)

    @field_validator("theme")
    @classmethod
    def theme_must_not_be_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("theme must not be blank")
        return value

    @field_validator("key_concepts")
    @classmethod
    def concepts_must_be_unique_and_nonblank(cls, values: list[str]) -> list[str]:
        concepts = [value.strip() for value in values]
        if any(not concept for concept in concepts):
            raise ValueError("key concepts must not be blank")
        if len({concept.casefold() for concept in concepts}) != len(concepts):
            raise ValueError("key concepts must be unique")
        return concepts

    @field_validator("lesson_summary")
    @classmethod
    def lesson_summary_must_not_be_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("lesson summary must not be blank")
        return value

    @field_validator("learning_objectives", "review_questions")
    @classmethod
    def course_material_must_be_unique_and_nonblank(
        cls,
        values: list[str],
    ) -> list[str]:
        items = [value.strip() for value in values]
        if any(not item for item in items):
            raise ValueError("course material must not be blank")
        if len({item.casefold() for item in items}) != len(items):
            raise ValueError("course material items must be unique")
        return items


class OutlineDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weeks: list[WeekOutline] = Field(min_length=1, max_length=52)

    @model_validator(mode="after")
    def weeks_must_be_in_order(self) -> "OutlineDraft":
        expected = list(range(1, len(self.weeks) + 1))
        actual = [week.week_number for week in self.weeks]
        if actual != expected:
            raise ValueError("week numbers must be sequential, starting at 1")
        return self


class SourceReference(BaseModel):
    provider: Literal["wikipedia", "gutenberg", "arxiv"]
    title: str
    url: str


class CourseOutline(BaseModel):
    topic: str
    weeks: list[WeekOutline]
    weekly_hours: float
    level: Literal["beginner", "intermediate", "advanced"]
    sources: list[SourceReference] = Field(default_factory=list)
