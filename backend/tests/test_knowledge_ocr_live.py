"""Opt-in real Tesseract OCR integration test for scanned PDF pages."""
import os
import shutil
from io import BytesIO

import pytest

LIVE_OCR = os.getenv("COMPANION_RUN_OCR_TESTS") == "1" and shutil.which("tesseract") is not None
pytestmark = pytest.mark.skipif(not LIVE_OCR, reason="real OCR test runs only in the dedicated CI step")


def test_scanned_pdf_page_is_ocr_indexed_with_provenance():
    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    from app.knowledge_library import _extract

    image = Image.new("RGB", (1600, 450), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 64)
    draw.text((70, 150), "COMPANION OCR TEST: DATABASE NORMALIZATION", fill="black", font=font)
    image_stream = BytesIO()
    image.save(image_stream, format="PNG")

    pdf_stream = BytesIO()
    document = canvas.Canvas(pdf_stream, pagesize=(800, 225))
    document.drawImage(ImageReader(BytesIO(image_stream.getvalue())), 0, 0, width=800, height=225)
    document.save()

    extracted, pages = _extract("scanned-notes.pdf", pdf_stream.getvalue())
    assert "DATABASE" in extracted.upper()
    assert "NORMALIZATION" in extracted.upper()
    assert pages[0]["extraction_method"] == "tesseract-ocr"
