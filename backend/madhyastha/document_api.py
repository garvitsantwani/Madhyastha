"""HTTP endpoint for extracting reviewable text from an uploaded document."""

from pathlib import PureWindowsPath
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel

from madhyastha.document_export import PassageMismatchError, create_word_draft
from madhyastha.document_intake import (
    DocumentIntakeError,
    extract_docx_paragraphs,
    extract_pdf_passages,
)

router = APIRouter(prefix="/documents", tags=["documents"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class DocumentPassage(BaseModel):
    number: int
    text: str
    page_number: int | None = None


class ExtractedDocument(BaseModel):
    filename: str
    passages: list[DocumentPassage]


def validate_upload(file: UploadFile) -> tuple[str, str]:
    filename = PureWindowsPath(file.filename or "").name
    extension = PureWindowsPath(filename).suffix.lower()
    if extension not in {".docx", ".pdf"}:
        raise HTTPException(status_code=415, detail="Choose a .docx or .pdf file.")
    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Choose a file no larger than 10 MiB.")
    return filename, extension


@router.post("/extract")
def extract_document(file: Annotated[UploadFile, File()]) -> ExtractedDocument:
    """Return numbered passages for the user to select."""
    filename, extension = validate_upload(file)
    try:
        if extension == ".docx":
            passages = [
                DocumentPassage(number=number, text=text)
                for number, text in enumerate(extract_docx_paragraphs(file.file), start=1)
            ]
        else:
            passages = [
                DocumentPassage(number=number, text=text, page_number=page)
                for number, (page, text) in enumerate(extract_pdf_passages(file.file), start=1)
            ]
    except DocumentIntakeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    return ExtractedDocument(filename=filename, passages=passages)


@router.post("/draft")
def download_draft(
    file: Annotated[UploadFile, File()],
    passage_number: Annotated[int, Form(ge=1)],
    original_text: Annotated[str, Form()],
    decision: Annotated[Literal["accept", "edit", "keep"], Form()],
    approved_text: Annotated[str | None, Form()] = None,
    draft_kind: Annotated[Literal["clean", "redline"], Form()] = "clean",
) -> Response:
    """Export one explicitly reviewed passage as a Word draft."""
    _, extension = validate_upload(file)
    original_text = original_text.replace("\r\n", "\n")
    if decision == "keep":
        approved_text = original_text
    if not approved_text or not approved_text.strip():
        raise HTTPException(status_code=422, detail="Enter the wording to include in the draft.")

    try:
        draft = create_word_draft(
            file.file,
            extension,
            passage_number,
            original_text,
            approved_text.replace("\r\n", "\n"),
            redline=draft_kind == "redline",
        )
    except PassageMismatchError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except DocumentIntakeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except ValueError:
        raise HTTPException(status_code=422, detail="The selected wording contains invalid characters.") from None

    filename = "madhyastha-redline.docx" if draft_kind == "redline" else "madhyastha-draft.docx"
    return Response(
        content=draft,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
