"""HTTP endpoint for extracting reviewable text from an uploaded document."""

from pathlib import PureWindowsPath
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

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


@router.post("/extract")
def extract_document(file: Annotated[UploadFile, File()]) -> ExtractedDocument:
    """Return numbered passages for the user to select."""
    filename = PureWindowsPath(file.filename or "").name
    extension = PureWindowsPath(filename).suffix.lower()
    if extension not in {".docx", ".pdf"}:
        raise HTTPException(status_code=415, detail="Choose a .docx or .pdf file.")
    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Choose a file no larger than 10 MiB.")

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
