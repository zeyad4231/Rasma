import io
from types import SimpleNamespace

import pytest
from PIL import Image

from rasma.config import Settings
from rasma.llm import LLM
from rasma.models import PageContent, Term

SAMPLE = PageContent(
    subject="maths",
    chapter_guess="Integration",
    concepts=["Constant of integration"],
    terms=[Term(term="Antiderivative", definition="A function whose derivative is f(x).")],
    page_examples=["Integrate 2x dx to get x^2 + C"],
)


class FakeClient:
    """Mimics `client.responses.parse` from the OpenAI SDK."""

    def __init__(self, parsed=SAMPLE, input_tokens=1000, cached_tokens=0, output_tokens=200):
        self.calls: list[dict] = []
        self._response = SimpleNamespace(
            output_parsed=parsed,
            model="gpt-6.1-sol",
            usage=SimpleNamespace(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                input_tokens_details=SimpleNamespace(cached_tokens=cached_tokens),
            ),
        )
        self.responses = SimpleNamespace(parse=self._parse)

    def _parse(self, **kwargs):
        self.calls.append(kwargs)
        return self._response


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
