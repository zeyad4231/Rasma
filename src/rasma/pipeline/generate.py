"""PageContent (+ page image) -> Explanation in DIRECT or STEPS format, with the code checks.

Temporary until Chunk 3, which adds the router, the plan step, INTERACTIVE and the repair loop.
"""

import time
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel

from rasma.llm import LLM
from rasma.models import MCQ, Block, Explanation, Format, Meta, PageContent, Step, Table, Term
from rasma.pipeline.check import check

MAX_TRIES = 2  # first try + one retry with the check problems
PROMPT = (Path(__file__).parent.parent / "prompts" / "generate.md").read_text(encoding="utf-8")


class DirectDraft(BaseModel):
    """What the model returns for DIRECT (structured output schema)."""

    title: str
    definitions: list[Term]
    text: str
    table: Table | None
    questions: list[MCQ]


class StepsDraft(BaseModel):
    """What the model returns for STEPS (structured output schema)."""

    title: str
    definitions: list[Term]
    steps: list[Step]
    text: str
    questions: list[MCQ]


def choose_format_temporary(page: PageContent) -> Format:
    # TODO(chunk 3): replace with the route step (format per concept, playbooks, cheap model).
    return "STEPS" if page.subject == "maths" else "DIRECT"


def _to_explanation(draft: DirectDraft | StepsDraft) -> Explanation:
    terms = [t.model_dump() for t in draft.definitions]
    blocks = [Block(kind="definitions", data={"terms": terms})]
    if isinstance(draft, StepsDraft):
        blocks.append(Block(kind="steps", data={"steps": [s.model_dump() for s in draft.steps]}))
        blocks.append(Block(kind="text", data={"text": draft.text}))
    else:
        blocks.append(Block(kind="text", data={"text": draft.text}))
        if draft.table is not None:
            blocks.append(Block(kind="table", data=draft.table.model_dump()))
    return Explanation(
        title=draft.title,
        definitions=draft.definitions,
        blocks=blocks,
        questions=draft.questions,
        meta=Meta(),
    )


@dataclass
class GenerateResult:
    explanation: Explanation
    format: Format
    cost_usd: float
    model: str


def generate(
    page: PageContent, page_png: bytes, llm: LLM, problems: list[str] | None = None
) -> GenerateResult:
    fmt = choose_format_temporary(page)
    text = f"Format: {fmt}\n\nPage description (JSON):\n{page.model_dump_json(indent=2)}"
    if problems:
        text += "\n\nProblems found in your last answer; fix all of them:\n" + "\n".join(
            f"- {p}" for p in problems
        )
    schema = StepsDraft if fmt == "STEPS" else DirectDraft
    result = llm.parse(
        model=llm.settings.strong_model,
        instructions=PROMPT,
        text=text,
        schema=schema,
        image_png=page_png,
    )
    return GenerateResult(
        explanation=_to_explanation(result.parsed),
        format=fmt,
        cost_usd=result.cost_usd,
        model=result.model,
    )


@dataclass
class CheckedResult:
    explanation: Explanation
    format: Format
    tries: int
    checks: dict[str, bool]
    check_failed: list[str]
    cost_usd: float
    models: list[str] = field(default_factory=list)
    generate_ms: int = 0
    check_ms: int = 0


def generate_checked(page: PageContent, page_png: bytes, llm: LLM) -> CheckedResult:
    """Generate, check, and if a check fails generate once more with the problems.

    Chunk 3 replaces this with the full repair loop and fallback.
    """
    gen_ms = check_ms = 0
    cost = 0.0
    models: list[str] = []
    problems: list[str] | None = None
    tries = 0
    while True:
        tries += 1
        start = time.perf_counter()
        gen = generate(page, page_png, llm, problems)
        gen_ms += round((time.perf_counter() - start) * 1000)
        cost += gen.cost_usd
        if gen.model not in models:
            models.append(gen.model)

        start = time.perf_counter()
        result = check(gen.explanation, page)
        check_ms += round((time.perf_counter() - start) * 1000)
        if result.ok or tries == MAX_TRIES:
            break
        problems = result.problems
    return CheckedResult(
        explanation=gen.explanation,
        format=gen.format,
        tries=tries,
        checks=result.checks,
        check_failed=result.problems,
        cost_usd=cost,
        models=models,
        generate_ms=gen_ms,
        check_ms=check_ms,
    )
