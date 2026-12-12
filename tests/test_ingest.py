import io

import pytest
from PIL import Image

from rasma.pipeline.ingest import IngestError, ingest

from .conftest import make_png


def two_page_pdf() -> bytes:
    pages = [Image.new("RGB", (400, 600), "white"), Image.new("RGB", (400, 600), "gray")]
    out = io.BytesIO()
    pages[0].save(out, format="PDF", save_all=True, append_images=pages[1:])
    return out.getvalue()


def test_pdf_page_2_renders_to_png():
    page = ingest(two_page_pdf(), page=2)
    assert page.png.startswith(b"\x89PNG")
    with Image.open(io.BytesIO(page.png)) as img:
        assert max(img.size) <= 1600


def test_pdf_page_out_of_range_rejected():
    with pytest.raises(IngestError, match="Page 3 does not exist"):
        ingest(two_page_pdf(), page=3)


def test_large_image_is_downscaled():
    out = io.BytesIO()
    Image.new("RGB", (4000, 3000), "white").save(out, format="JPEG")
    page = ingest(out.getvalue())
    assert page.text == ""
    with Image.open(io.BytesIO(page.png)) as img:
        assert img.size == (1600, 1200)


def test_small_png_kept():
    page = ingest(make_png(200, 100))
    with Image.open(io.BytesIO(page.png)) as img:
        assert img.size == (200, 100)


def test_text_file_rejected():
    with pytest.raises(IngestError, match="Unsupported file type"):
        ingest(b"just some notes\n")


def test_11_mb_file_rejected():
    with pytest.raises(IngestError, match="limit is 10 MB"):
        ingest(b"%PDF-" + b"0" * (11 * 1024 * 1024))
