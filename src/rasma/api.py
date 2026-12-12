"""HTTP API. For now /explain runs ingest + understand; later chunks extend it."""

import time
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from rasma.config import get_settings
from rasma.llm import LLM, LLMError
from rasma.models import Meta, PageContent
from rasma.pipeline.ingest import IngestError, ingest
from rasma.pipeline.understand import understand

app = FastAPI(title="Rasma")


class ExplainResponse(BaseModel):
    page_content: PageContent
    meta: Meta


def get_llm() -> LLM:
    """Dependency, so tests can swap in a fake client."""
    try:
        return LLM(settings=get_settings())
    except LLMError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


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
        result = understand(page_input, llm)
    except LLMError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    meta = Meta(
        cost_usd=result.cost_usd,
        latency_ms=round((time.perf_counter() - start) * 1000),
        models=[result.model],
    )
    return ExplainResponse(page_content=result.parsed, meta=meta)
