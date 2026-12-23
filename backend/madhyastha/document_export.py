"""Create clean and redlined Word drafts from a reviewed passage."""

import re
from difflib import SequenceMatcher
from io import BytesIO
from typing import BinaryIO

from docx import Document
from docx.shared import RGBColor
from docx.text.paragraph import Paragraph

from madhyastha.document_intake import (
    extract_pdf_passages,
    open_word_document,
    word_body_paragraphs,
)


class PassageMismatchError(ValueError):
    """The supplied file does not match the reviewer-selected passage."""


def write_passage(paragraph: Paragraph, original: str, approved: str, redline: bool) -> None:
    if original == approved:
        return
    if not redline:
        paragraph.text = approved
        return

    original_tokens = re.findall(r"\S+|\s+", original)
    approved_tokens = re.findall(r"\S+|\s+", approved)
    changes = SequenceMatcher(None, original_tokens, approved_tokens, autojunk=False)
    paragraph.clear()
    for tag, old_start, old_end, new_start, new_end in changes.get_opcodes():
        if tag == "equal":
            paragraph.add_run("".join(original_tokens[old_start:old_end]))
        if tag in {"replace", "delete"}:
            removed = paragraph.add_run("".join(original_tokens[old_start:old_end]))
            removed.font.strike = True
            removed.font.color.rgb = RGBColor.from_string("9B2226")
        if tag in {"replace", "insert"}:
            added = paragraph.add_run("".join(approved_tokens[new_start:new_end]))
            added.underline = True
            added.font.color.rgb = RGBColor.from_string("005F43")


def create_word_draft(
    document_file: BinaryIO,
    extension: str,
    passage_number: int,
    original_text: str,
    approved_text: str,
    *,
    redline: bool = False,
) -> bytes:
    index = passage_number - 1
    if extension == ".docx":
        draft = open_word_document(document_file)
        paragraphs = word_body_paragraphs(draft)
    else:
        passages = [text for _, text in extract_pdf_passages(document_file)]
        draft = Document()
        paragraphs = [draft.add_paragraph(passage) for passage in passages]

    if not 0 <= index < len(paragraphs) or paragraphs[index].text != original_text:
        raise PassageMismatchError("The selected passage changed. Extract the file again.")
    write_passage(paragraphs[index], original_text, approved_text, redline)

    output = BytesIO()
    draft.save(output)
    return output.getvalue()
