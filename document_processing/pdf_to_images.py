import base64
import io
from typing import List

from pdf2image import convert_from_path


def pdf_to_images(pdf_path: str, dpi: int = 150) -> List[str]:
    """Convert PDF pages to base64-encoded JPEG images."""
    pages = convert_from_path(pdf_path, dpi=dpi, fmt="jpeg")
    encoded_images: List[str] = []

    for page in pages:
        buffer = io.BytesIO()
        page.save(buffer, format="JPEG", quality=85)
        encoded_images.append(base64.b64encode(buffer.getvalue()).decode("utf-8"))

    return encoded_images
