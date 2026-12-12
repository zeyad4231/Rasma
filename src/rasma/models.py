"""Pydantic data contracts (SPEC section 6) with the single-model rules from section 7."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

MAX_DEFINITION_WORDS = 30
Format = Literal["DIRECT", "STEPS", "INTERACTIVE"]
Component = Literal[
    "worked-steps", "definition-cards", "function-explorer", "process-stepper", "freeform"
]


class Term(BaseModel):
    term: str
    definition: str

    @field_validator("definition")
    @classmethod
    def _short_definition(cls, v: str) -> str:
        words = len(v.split())
        if words > MAX_DEFINITION_WORDS:
            raise ValueError(f"definition has {words} words; max is {MAX_DEFINITION_WORDS}")
        return v


class PageContent(BaseModel):
    subject: Literal["maths", "cs", "other"]
    chapter_guess: str | None
    concepts: list[str]
    terms: list[Term]
    page_examples: list[str]


class Route(BaseModel):
    concept: str
    format: Format
    component: Component | None
    reason: str


class Block(BaseModel):
    """One renderable unit. `data` is validated per kind in later chunks."""

    kind: Literal["text", "definitions", "steps", "component", "freeform"]
    data: dict


class MCQ(BaseModel):
    q: str
    options: list[str] = Field(min_length=2)
    answer: int
    concept: str

    @model_validator(mode="after")
    def _valid_question(self) -> "MCQ":
        if len({o.strip().lower() for o in self.options}) != len(self.options):
            raise ValueError("options must be unique")
        if not 0 <= self.answer < len(self.options):
            raise ValueError(f"answer index {self.answer} is out of range")
        return self


class Meta(BaseModel):
    format: Format | None = None
    tries: int = 0
    checks: dict[str, bool] = {}
    cost_usd: float = 0.0
    latency_ms: int = 0
    models: list[str] = []


class Explanation(BaseModel):
    title: str
    definitions: list[Term] = Field(min_length=1)
    blocks: list[Block]
    questions: list[MCQ] = Field(min_length=2, max_length=3)
    meta: Meta

    @model_validator(mode="after")
    def _one_main_visual(self) -> "Explanation":
        visuals = sum(b.kind in ("component", "freeform") for b in self.blocks)
        if visuals > 1:
            raise ValueError(f"{visuals} main visuals; max is 1")
        return self
