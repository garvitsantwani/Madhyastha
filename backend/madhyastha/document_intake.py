"""Read the body paragraphs of a local Word document."""

from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from lxml.etree import XMLSyntaxError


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
