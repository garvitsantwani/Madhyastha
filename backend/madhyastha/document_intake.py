"""Read reviewable passages from local Word and PDF documents."""

import re
from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from lxml.etree import XMLSyntaxError
from pypdf import PdfReader
from pypdf.errors import PdfReadError


class DocumentIntakeError(ValueError):
    """An intake error suitable for showing to the terminal user."""


def read_docx_paragraphs(path: Path) -> list[str]:
    """Read nonblank body paragraphs in document order, preserving their text."""
    if path.suffix.lower() != ".docx":
        raise DocumentIntakeError("Choose a Word .docx file.")

    try:
        with path.open("rb") as document_file:
            document = Document(document_file)
            paragraphs = [paragraph.text for paragraph in document.paragraphs]
    except OSError:
        raise DocumentIntakeError("Cannot read the file. Check the path and permissions.") from None
    except (PackageNotFoundError, BadZipFile, KeyError, ValueError, XMLSyntaxError):
        raise DocumentIntakeError("Cannot open this file as a valid Word document.") from None

    paragraphs = [text for text in paragraphs if text.strip()]
    if not paragraphs:
        raise DocumentIntakeError("The Word document has no readable body paragraphs.")
    return paragraphs

def read_pdf_passages(path: Path) -> list[tuple[int, str]]:
    """Read nonblank text blocks in page order, with one-based page numbers."""
    if path.suffix.lower() != ".pdf":
        raise DocumentIntakeError("Choose a PDF file.")

    passages = []
    try:
        with path.open("rb") as document_file:
            document = PdfReader(document_file)
            if document.is_encrypted:
                raise DocumentIntakeError("Choose an unencrypted PDF.")
            for page_number, page in enumerate(document.pages, start=1):
                page_text = page.extract_text(extraction_mode="layout")
                passages.extend(
                    (page_number, text.strip())
                    for text in re.split(r"\n[ \t]*\n", page_text)
                    if text.strip()
                )
    except OSError:
        raise DocumentIntakeError("Cannot read the file. Check the path and permissions.") from None
    except PdfReadError:
        raise DocumentIntakeError("Cannot open this file as a valid PDF.") from None

    if not passages:
        raise DocumentIntakeError(
            "This PDF has no readable text. Scanned pages need OCR before review."
        )
    return passages
