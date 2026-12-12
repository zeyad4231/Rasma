"""Pydantic data contracts (SPEC section 6).

The content rules from SPEC section 7 (word limits, unique options, 2-3 questions...) live in
`pipeline/check.py`, not here, so that a model answer that breaks them can still be parsed,
reported back to the model for a retry, and returned with `meta.check_failed` if it fails again.
"""

from typing import Literal

from pydantic import BaseModel, model_validator

Format = Literal["DIRECT", "STEPS", "INTERACTIVE"]
Component = Literal[
    "worked-steps", "definition-cards", "function-explorer", "process-stepper", "freeform"
]


class Term(BaseModel):
    term: str
    definition: str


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


class Step(BaseModel):
    label: str  # short, plain words, may contain inline $...$ maths
    math: str  # one LaTeX line, rendered with KaTeX (no $ delimiters)


class Table(BaseModel):
    headers: list[str]
    rows: list[list[str]]


class Block(BaseModel):
    """One renderable unit. `data` by kind:

    - definitions: {"terms": [Term, ...]}
    - text: {"text": str}  (paragraphs split by blank lines, inline $...$ maths)
    - table: {"headers": [str], "rows": [[str]]}
    - steps: {"steps": [Step, ...]}
    - component / freeform: Chunk 3
    """

    kind: Literal["text", "definitions", "table", "steps", "component", "freeform"]
    data: dict


class MCQ(BaseModel):
    q: str
    options: list[str]
    answer: int
    concept: str


class Meta(BaseModel):
    format: Format | None = None
    tries: int = 0
    checks: dict[str, bool] = {}
    check_failed: list[str] = []
    cost_usd: float = 0.0
    latency_ms: int = 0
    step_latency_ms: dict[str, int] = {}
    models: list[str] = []


class Explanation(BaseModel):
    title: str
    definitions: list[Term]
    blocks: list[Block]
    questions: list[MCQ]
    meta: Meta

    @model_validator(mode="after")
    def _one_main_visual(self) -> "Explanation":
        visuals = sum(b.kind in ("component", "freeform") for b in self.blocks)
        if visuals > 1:
            raise ValueError(f"{visuals} main visuals; max is 1")
        return self
