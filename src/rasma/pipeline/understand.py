"""Read a page: image (+ text) -> PageContent, using the strong model."""

from pathlib import Path

from rasma.llm import LLM, LLMResult
from rasma.models import PageContent
from rasma.pipeline.ingest import PageInput

PROMPT = (Path(__file__).parent.parent / "prompts" / "understand.md").read_text(encoding="utf-8")


def understand(page: PageInput, llm: LLM) -> LLMResult[PageContent]:
    if page.text:
        text = f"Extracted text from the PDF page:\n\n{page.text}"
    else:
        text = "No extracted text is available; read everything from the image."
    return llm.parse(
        model=llm.settings.strong_model,
        instructions=PROMPT,
        text=text,
        schema=PageContent,
        image_png=page.png,
    )
