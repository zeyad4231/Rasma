from fastapi.testclient import TestClient

from rasma.api import app, get_llm
from rasma.pipeline.ingest import PageInput
from rasma.pipeline.understand import understand

from .conftest import SAMPLE, make_png


def test_understand_uses_strong_model_and_image(fake_llm, fake_client):
    result = understand(PageInput(png=make_png(), text="Integration by parts"), fake_llm)
    assert result.parsed == SAMPLE
    call = fake_client.calls[0]
    assert call["model"] == "gpt-6.1-sol"
    assert "Integration by parts" in call["input"][0]["content"][0]["text"]


def client_with(fake_llm) -> TestClient:
    app.dependency_overrides[get_llm] = lambda: fake_llm
    return TestClient(app)


def test_health():
    assert TestClient(app).get("/health").json() == {"status": "ok"}


def test_explain_returns_page_content_and_meta(fake_llm):
    r = client_with(fake_llm).post("/explain", files={"file": ("p.png", make_png(), "image/png")})
    app.dependency_overrides.clear()
    assert r.status_code == 200
    body = r.json()
    assert body["page_content"]["subject"] == "maths"
    assert body["meta"]["models"] == ["gpt-6.1-sol"]
    assert body["meta"]["cost_usd"] > 0


def test_explain_bad_upload_returns_400(fake_llm):
    r = client_with(fake_llm).post("/explain", files={"file": ("n.txt", b"hello", "text/plain")})
    app.dependency_overrides.clear()
    assert r.status_code == 400
    assert "Unsupported file type" in r.json()["detail"]
