"""Check the document upload route using synthetic files."""

import asyncio
from io import BytesIO

import pytest
from docx import Document
from httpx import ASGITransport, AsyncClient, Response

from madhyastha.main import app


async def upload(filename: str, content: bytes) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        return await client.post("/documents/extract", files={"file": (filename, content)})


def test_word_upload_returns_numbered_passages() -> None:
    document = Document()
    document.add_heading("Sample Contract")
    document.add_paragraph("Payment is due within 30 days.")
    buffer = BytesIO()
    document.save(buffer)

    response = asyncio.run(upload("Sample.docx", buffer.getvalue()))

    assert response.status_code == 200
    assert response.json() == {
        "filename": "Sample.docx",
        "passages": [
            {"number": 1, "text": "Sample Contract", "page_number": None},
            {"number": 2, "text": "Payment is due within 30 days.", "page_number": None},
        ],
    }


@pytest.mark.parametrize(("filename", "status_code"), [("bad.txt", 415), ("bad.pdf", 422)])
def test_upload_returns_useful_status_for_unreadable_input(
    filename: str, status_code: int
) -> None:
    response = asyncio.run(upload(filename, b"not a supported document"))

    assert response.status_code == status_code
    assert response.json()["detail"]


def test_upload_rejects_oversized_file(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("madhyastha.document_api.MAX_UPLOAD_BYTES", 8)
    response = asyncio.run(upload("big.docx", b"123456789"))

    assert response.status_code == 413

async def request_draft(
    decision: str, original: str, approved: str | None = None, draft_kind: str = "clean"
) -> Response:
    document = Document()
    document.add_heading("Services Agreement")
    document.add_paragraph("Payment is due within 30 days.\nOnly undisputed invoices are due.")
    document.add_paragraph("Confidentiality survives termination.")
    buffer = BytesIO()
    document.save(buffer)
    fields = {
        "passage_number": "2",
        "original_text": original,
        "decision": decision,
        "draft_kind": draft_kind,
    }
    if approved is not None:
        fields["approved_text"] = approved

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        return await client.post(
            "/documents/draft",
            data=fields,
            files={"file": ("Agreement.docx", buffer.getvalue())},
        )


@pytest.mark.parametrize("decision", ["accept", "edit", "keep"])
def test_draft_applies_review_only_to_selected_word_paragraph(decision: str) -> None:
    original = "Payment is due within 30 days.\r\nOnly undisputed invoices are due."
    approved = "Payment is due within 45 days."
    response = asyncio.run(request_draft(decision, original, approved))

    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    draft = Document(BytesIO(response.content))
    assert [paragraph.text for paragraph in draft.paragraphs] == [
        "Services Agreement",
        original.replace("\r\n", "\n") if decision == "keep" else approved,
        "Confidentiality survives termination.",
    ]


def test_draft_rejects_stale_selection_and_blank_edit() -> None:
    stale = asyncio.run(request_draft("keep", "Different clause."))
    blank = asyncio.run(request_draft("edit", "Different clause.", " "))

    assert stale.status_code == 409
    assert blank.status_code == 422

def test_redline_marks_changes_and_preserves_both_versions() -> None:
    original = "Payment is due within 30 days.\nOnly undisputed invoices are due."
    approved = "Payment is due within 45 days.\nOnly undisputed invoices are due."
    response = asyncio.run(request_draft("edit", original, approved, draft_kind="redline"))

    assert response.status_code == 200
    assert "madhyastha-redline.docx" in response.headers["content-disposition"]
    draft = Document(BytesIO(response.content))
    runs = draft.paragraphs[1].runs
    assert "".join(run.text for run in runs if not run.underline) == original
    assert "".join(run.text for run in runs if not run.font.strike) == approved
    assert any(run.font.strike and run.text == "30" for run in runs)
    assert any(run.underline and run.text == "45" for run in runs)
    assert draft.paragraphs[2].text == "Confidentiality survives termination."
