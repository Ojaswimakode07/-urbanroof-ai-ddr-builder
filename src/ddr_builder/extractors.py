from __future__ import annotations

from pathlib import Path
from typing import List

import fitz
from pypdf import PdfReader

from .models import DocumentExtraction, ExtractedImage


def extract_document(pdf_path: str, document_type: str, assets_dir: Path) -> DocumentExtraction:
    pdf_file = Path(pdf_path)
    reader = PdfReader(str(pdf_file))
    pages: List[str] = []

    for page in reader.pages:
        text = (page.extract_text() or "").strip()
        pages.append(text)

    images = _extract_images_with_pymupdf(pdf_file, document_type, assets_dir)
    full_text = "\n\n".join(page for page in pages if page).strip()

    return DocumentExtraction(
        document_type=document_type,
        file_path=str(pdf_file),
        full_text=full_text or "Not Available",
        pages=pages,
        images=images,
    )


def _extract_images_with_pymupdf(pdf_file: Path, document_type: str, assets_dir: Path) -> List[ExtractedImage]:
    assets_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_file)
    extracted: List[ExtractedImage] = []

    for page_index in range(len(doc)):
        page = doc.load_page(page_index)
        image_list = page.get_images(full=True)

        for image_index, image_info in enumerate(image_list, start=1):
            xref = image_info[0]
            image = doc.extract_image(xref)
            image_bytes = image["image"]
            ext = image.get("ext", "png")
            image_name = f"{document_type}_page_{page_index + 1}_img_{image_index}.{ext}"
            image_path = assets_dir / image_name

            with image_path.open("wb") as file_obj:
                file_obj.write(image_bytes)

            extracted.append(
                ExtractedImage(
                    source_document=document_type,
                    page_number=page_index + 1,
                    image_path=str(Path("assets") / image_name),
                    caption_hint=f"{document_type.title()} image from page {page_index + 1}",
                )
            )

    return extracted
