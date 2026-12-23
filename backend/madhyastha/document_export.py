"""Create a Word draft after a reviewer chooses one passage's wording."""

from io import BytesIO
from typing import BinaryIO

from docx import Document

from madhyastha.document_intake import (
    extract_pdf_passages,
    open_word_document,
    word_body_paragraphs,
)


class PassageMismatchError(ValueError):
    """The supplied file does not match the reviewer-selected passage."""


def create_word_draft(
    document_file: BinaryIO,
    extension: str,
    passage_number: int,
    original_text: str,
    approved_text: str,
) -> bytes:
    index = passage_number - 1
    if extension == ".docx":
        draft = open_word_document(document_file)
        paragraphs = word_body_paragraphs(draft)
        if not 0 <= index < len(paragraphs) or paragraphs[index].text != original_text:
            raise PassageMismatchError("The selected passage changed. Extract the file again.")
        if approved_text != original_text:
            paragraphs[index].text = approved_text
    else:
        passages = [text for _, text in extract_pdf_passages(document_file)]
        if not 0 <= index < len(passages) or passages[index] != original_text:
            raise PassageMismatchError("The selected passage changed. Extract the file again.")
        passages[index] = approved_text
        draft = Document()
        for passage in passages:
            draft.add_paragraph(passage)

    output = BytesIO()
    draft.save(output)
    return output.getvalue()
