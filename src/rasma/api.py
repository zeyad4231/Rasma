"""HTTP API and the web app. /explain runs ingest -> understand -> generate -> check."""

import base64
import mimetypes
import time
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from rasma.config import get_settings
from rasma.llm import LLM, LLMError
from rasma.models import Explanation, Meta, PageContent
from rasma.pipeline.generate import generate_checked
from rasma.pipeline.ingest import IngestError, ingest
from rasma.pipeline.understand import understand

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
# Windows can map .js to text/plain in the registry; browsers refuse to run modules served so.
mimetypes.add_type("text/javascript", ".js")

app = FastAPI(title="Rasma")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


class ExplainResponse(BaseModel):
    explanation: Explanation
    page_content: PageContent
    page_image_png_b64: str
    meta: Meta


def get_llm() -> LLM:
    """Dependency, so tests can swap in a fake client."""
    try:
        return LLM(settings=get_settings())
    except LLMError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


def _ms_since(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/explain")
def explain(
    file: Annotated[UploadFile, File()],
    llm: Annotated[LLM, Depends(get_llm)],
    page: Annotated[int | None, Form()] = None,
) -> ExplainResponse:
    start = time.perf_counter()
    max_bytes = llm.settings.max_upload_bytes
    data = file.file.read(max_bytes + 1)  # one byte over is enough to reject it
    try:
        page_input = ingest(data, page=page, max_bytes=max_bytes)
    except IngestError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    try:
        t = time.perf_counter()
        understood = understand(page_input, llm)
        understand_ms = _ms_since(t)
        result = generate_checked(understood.parsed, page_input.png, llm)
    except LLMError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e

    models = [understood.model] + [m for m in result.models if m != understood.model]
    meta = Meta(
        format=result.format,
        tries=result.tries,
        checks=result.checks,
        check_failed=result.check_failed,
        cost_usd=understood.cost_usd + result.cost_usd,
        latency_ms=_ms_since(start),
        step_latency_ms={
            "understand": understand_ms,
            "generate": result.generate_ms,
            "check": result.check_ms,
        },
        models=models,
    )
    explanation = result.explanation.model_copy(update={"meta": meta})
    return ExplainResponse(
        explanation=explanation,
        page_content=understood.parsed,
        page_image_png_b64=base64.b64encode(page_input.png).decode(),
        meta=meta,
    )
