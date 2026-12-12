import base64

from fastapi.testclient import TestClient

from rasma.api import app, get_llm
from rasma.llm import LLM
from rasma.models import PageContent
from rasma.pipeline.generate import StepsDraft
from rasma.pipeline.ingest import PageInput
from rasma.pipeline.understand import understand

from .conftest import SAMPLE, FakeClient, make_png, steps_draft


def test_understand_uses_strong_model_and_image(fake_llm, fake_client):
    result = understand(PageInput(png=make_png(), text="Integration by parts"), fake_llm)
    assert result.parsed == SAMPLE
    call = fake_client.calls[0]
    assert call["model"] == "gpt-6.1-sol"
    assert "Integration by parts" in call["input"][0]["content"][0]["text"]


def test_understand_prompt_reads_header_and_footer_for_chapter():
    from rasma.pipeline.understand import PROMPT

    assert "header and footer" in PROMPT and "Chapter 4 - Software" in PROMPT


def client_with(llm) -> TestClient:
    app.dependency_overrides[get_llm] = lambda: llm
    return TestClient(app)


def test_health():
    assert TestClient(app).get("/health").json() == {"status": "ok"}


def test_explain_runs_the_full_pipeline(settings):
    fake = FakeClient(parsed={PageContent: SAMPLE, StepsDraft: steps_draft()})
    r = client_with(LLM(client=fake, settings=settings)).post(
        "/explain", files={"file": ("p.png", make_png(), "image/png")}
    )
    app.dependency_overrides.clear()
    assert r.status_code == 200
    body = r.json()
    assert body["page_content"]["subject"] == "maths"
    assert body["explanation"]["title"] == "The constant of integration"
    assert base64.b64decode(body["page_image_png_b64"]).startswith(b"\x89PNG")
    meta = body["meta"]
    assert meta["format"] == "STEPS"
    assert meta["tries"] == 1 and meta["check_failed"] == []
    assert set(meta["step_latency_ms"]) == {"understand", "generate", "check"}
    assert meta["cost_usd"] > 0 and meta["latency_ms"] >= 0
    assert body["explanation"]["meta"] == meta


def test_explain_bad_upload_returns_400(fake_llm):
    r = client_with(fake_llm).post("/explain", files={"file": ("n.txt", b"hello", "text/plain")})
    app.dependency_overrides.clear()
    assert r.status_code == 400
    assert "Unsupported file type" in r.json()["detail"]


def test_index_and_static_files_are_served():
    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    assert "<title>Rasma</title>" in r.text
    for path in ["/static/app.js", "/static/components/worked-steps.js", "/static/styles.css"]:
        r = client.get(path)
        assert r.status_code == 200, path
    assert "javascript" in client.get("/static/app.js").headers["content-type"]
