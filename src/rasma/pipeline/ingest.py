"""Turn an upload (PDF page or image) into a PNG plus any extracted text. Nothing is stored."""

import io
from dataclasses import dataclass

import pypdfium2 as pdfium
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1600
MAX_BYTES = 10 * 1024 * 1024
PDF_RENDER_SCALE = 2  # 144 dpi before downscaling; sharp enough to read small print


class IngestError(ValueError):
    """Bad input; the message is safe to show to the user."""


@dataclass(frozen=True)
class PageInput:
    png: bytes
    text: str


def _kind(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _to_png(img: Image.Image) -> bytes:
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "RGBA", "L"):
        img = img.convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))  # keeps aspect ratio, never upscales
    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


def ingest(data: bytes, page: int | None = None, max_bytes: int = MAX_BYTES) -> PageInput:
    """PDF bytes + 1-based page, or PNG/JPEG/WEBP bytes, to a PNG (longest side <= 1600 px)."""
    if not data:
        raise IngestError("The file is empty.")
    if len(data) > max_bytes:
        raise IngestError(
            f"The file is {len(data) / 1024 / 1024:.1f} MB; the limit is "
            f"{max_bytes / 1024 / 1024:.0f} MB."
        )
    kind = _kind(data)
    if kind is None:
        raise IngestError("Unsupported file type. Upload a PDF or a PNG, JPEG or WEBP image.")
    if kind == "pdf":
        return _ingest_pdf(data, page or 1)
    try:
        with Image.open(io.BytesIO(data)) as img:
            img.load()
            return PageInput(png=_to_png(img), text="")
    except (UnidentifiedImageError, OSError) as e:
        raise IngestError("The image could not be read; it may be damaged.") from e


def _ingest_pdf(data: bytes, page: int) -> PageInput:
    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as e:
        msg = "The PDF could not be read; it may be damaged or password-protected."
        raise IngestError(msg) from e
    try:
        n = len(pdf)
        if not 1 <= page <= n:
            raise IngestError(f"Page {page} does not exist: this PDF has {n} page(s).")
        pdf_page = pdf[page - 1]
        img = pdf_page.render(scale=PDF_RENDER_SCALE).to_pil()
        text = pdf_page.get_textpage().get_text_bounded().strip()
        return PageInput(png=_to_png(img), text=text)
    finally:
        pdf.close()
