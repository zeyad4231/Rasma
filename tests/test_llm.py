import pytest

from rasma.llm import cost_usd
from rasma.models import PageContent

from .conftest import FakeClient


def test_cost_strong_model():
    # 1M input at $2 + 100k output at $10/M = $2 + $1
    assert cost_usd("gpt-6.1-sol", 1_000_000, 100_000) == pytest.approx(3.0)


def test_cost_with_cached_tokens():
    # 10k input of which 4k cached: 6k*$2 + 4k*$0.10 + 1k*$10, per 1M
    expected = (6_000 * 2.00 + 4_000 * 0.10 + 1_000 * 10.00) / 1_000_000
    assert cost_usd("gpt-6.1-sol", 10_000, 1_000, cached_tokens=4_000) == pytest.approx(expected)


def test_cost_cheap_model():
    assert cost_usd("gpt-6-luna", 1_000_000, 1_000_000) == pytest.approx(0.60)


def test_parse_returns_usage_and_cost(settings):
    from rasma.llm import LLM

    client = FakeClient(input_tokens=2_000, output_tokens=500)
    result = LLM(client=client, settings=settings).parse(
        model="gpt-6.1-sol", instructions="x", text="y", schema=PageContent, image_png=b"png"
    )
    assert result.cost_usd == pytest.approx((2_000 * 2.00 + 500 * 10.00) / 1_000_000)
    assert result.model == "gpt-6.1-sol"
    content = client.calls[0]["input"][0]["content"]
    assert content[1]["image_url"].startswith("data:image/png;base64,")
