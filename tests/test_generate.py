from rasma.llm import LLM
from rasma.models import Term
from rasma.pipeline.generate import (
    DirectDraft,
    StepsDraft,
    choose_format_temporary,
    generate,
    generate_checked,
)

from .conftest import CS_PAGE, SAMPLE, FakeClient, direct_draft, make_png, steps_draft


def test_maths_page_gives_steps(settings):
    client = FakeClient(parsed={StepsDraft: steps_draft()})
    result = generate(SAMPLE, make_png(), LLM(client=client, settings=settings))
    assert result.format == "STEPS"
    assert client.calls[0]["text_format"] is StepsDraft
    assert client.calls[0]["model"] == "gpt-6.1-sol"
    kinds = [b.kind for b in result.explanation.blocks]
    assert kinds == ["definitions", "steps", "text"]
    assert result.explanation.blocks[1].data["steps"][1]["math"] == "x^2 + C"


def test_cs_page_gives_direct(settings):
    client = FakeClient(parsed={DirectDraft: direct_draft()})
    result = generate(CS_PAGE, make_png(), LLM(client=client, settings=settings))
    assert result.format == "DIRECT"
    assert [b.kind for b in result.explanation.blocks] == ["definitions", "text"]


def test_choose_format_temporary():
    assert choose_format_temporary(SAMPLE) == "STEPS"
    assert choose_format_temporary(CS_PAGE.model_copy(update={"subject": "other"})) == "DIRECT"


def test_failed_check_retries_once_with_problems(settings):
    bad = direct_draft(text=" ".join(["word"] * 200))
    client = FakeClient(parsed={DirectDraft: [bad, direct_draft()]})
    result = generate_checked(CS_PAGE, make_png(), LLM(client=client, settings=settings))
    assert result.tries == 2
    assert result.check_failed == []
    assert len(client.calls) == 2
    assert "200 words; the limit is 180" in client.calls[1]["input"][0]["content"][0]["text"]
    assert result.cost_usd > 0


def test_second_failure_returns_with_check_failed(settings):
    bad = direct_draft(definitions=[Term(term="Interrupt", definition=" ".join(["w"] * 35))])
    client = FakeClient(parsed={DirectDraft: [bad]})
    result = generate_checked(CS_PAGE, make_png(), LLM(client=client, settings=settings))
    assert result.tries == 2
    assert len(client.calls) == 2
    assert result.checks["definition_length"] is False
    assert '"Interrupt" has 35 words' in result.check_failed[0]
