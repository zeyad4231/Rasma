import io
from types import SimpleNamespace

import pytest
from PIL import Image

from rasma.config import Settings
from rasma.llm import LLM
from rasma.models import MCQ, PageContent, Step, Term
from rasma.pipeline.generate import DirectDraft, StepsDraft

SAMPLE = PageContent(
    subject="maths",
    chapter_guess="Integration",
    concepts=["Constant of integration"],
    terms=[Term(term="Antiderivative", definition="A function whose derivative is f(x).")],
    page_examples=["Integrate 2x dx to get x^2 + C"],
)


class FakeClient:
    """Mimics `client.responses.parse` from the OpenAI SDK.

    `parsed` is one model returned for every call, or a dict {schema class: model or list of
    models}; a list is returned in order, and its last item repeats.
    """

    def __init__(self, parsed=SAMPLE, input_tokens=1000, cached_tokens=0, output_tokens=200):
        self.calls: list[dict] = []
        self._parsed = parsed
        self._usage = SimpleNamespace(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_tokens_details=SimpleNamespace(cached_tokens=cached_tokens),
        )
        self.responses = SimpleNamespace(parse=self._parse)

    def _parse(self, **kwargs):
        self.calls.append(kwargs)
        parsed = self._parsed
        if isinstance(parsed, dict):
            parsed = parsed[kwargs["text_format"]]
            if isinstance(parsed, list):
                parsed = parsed.pop(0) if len(parsed) > 1 else parsed[0]
        return SimpleNamespace(output_parsed=parsed, model="gpt-6.1-sol", usage=self._usage)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openai_api_key="test-key")


@pytest.fixture
def fake_client() -> FakeClient:
    return FakeClient()


@pytest.fixture
def fake_llm(fake_client, settings) -> LLM:
    return LLM(client=fake_client, settings=settings)


def make_png(width: int = 200, height: int = 100) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(out, format="PNG")
    return out.getvalue()


CS_PAGE = PageContent(
    subject="cs",
    chapter_guess="Chapter 4 - Software",
    concepts=["Interrupts"],
    terms=[
        Term(term="Interrupt", definition="A signal that makes the CPU pause its current task."),
        Term(term="Firmware", definition="Software stored in read-only memory on a device."),
    ],
    page_examples=[],
)


def mcqs(n: int = 2) -> list[MCQ]:
    return [
        MCQ(q=f"Question {i}?", options=["A", "B", "C"], answer=1, concept="Interrupts")
        for i in range(n)
    ]


def steps_draft(**overrides) -> StepsDraft:
    fields = dict(
        title="The constant of integration",
        definitions=[Term(term="Antiderivative", definition="A function whose derivative is f.")],
        steps=[
            Step(label="Integrate each term", math=r"\int 2x\,dx = x^2"),
            Step(label="Add the constant", math="x^2 + C"),
        ],
        text="Always add $C$: every antiderivative is one of a family.",
        questions=mcqs(),
    )
    return StepsDraft(**(fields | overrides))


def direct_draft(**overrides) -> DirectDraft:
    fields = dict(
        title="Interrupts",
        definitions=[CS_PAGE.terms[0]],
        text="An interrupt stops the CPU so it can handle an urgent event.",
        table=None,
        questions=mcqs(),
    )
    return DirectDraft(**(fields | overrides))
