"""Test text-based PDF extraction and selection without model calls."""

import asyncio
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest
from docx import Document
from httpx import ASGITransport, AsyncClient, Response
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from madhyastha.document_intake import DocumentIntakeError, read_pdf_passages
from madhyastha.main import app
from madhyastha.negotiation_demo import main


@pytest.fixture
def contract_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "Sample Contract.pdf"
    writer = PdfWriter()
    for clause in (b"Payment is due within 30 days.", b"Either party may terminate on notice."):
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        })
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 12 Tf 50 700 Td (" + clause + b") Tj ET")
        page[NameObject("/Contents")] = content
    writer.write(path)
    return path


def test_pdf_reads_passages_with_page_numbers(contract_pdf: Path) -> None:
    assert read_pdf_passages(contract_pdf) == [
        (1, "Payment is due within 30 days."),
        (2, "Either party may terminate on notice."),
    ]


def test_image_only_or_blank_pdf_has_useful_error(tmp_path: Path) -> None:
    path = tmp_path / "Blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.write(path)

    with pytest.raises(DocumentIntakeError, match="no readable text"):
        read_pdf_passages(path)


def test_pdf_demo_passes_only_selected_text(
    contract_pdf: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with (
        patch("builtins.input", side_effect=["2", "termination", "", "", ""]),
        patch("madhyastha.negotiation_demo.Settings"),
        patch("madhyastha.negotiation_demo.run_demo", return_value={}) as run,
    ):
        assert main(["--pdf", str(contract_pdf)]) == 0

    entered = run.call_args.args[1]
    assert entered.original_clause == "Either party may terminate on notice."
    assert "2. (page 2)" in capsys.readouterr().out

def test_pdf_upload_preserves_page_numbers(contract_pdf: Path) -> None:
    async def upload_pdf() -> Response:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            return await client.post(
                "/documents/extract",
                files={"file": (contract_pdf.name, contract_pdf.read_bytes())},
            )

    response = asyncio.run(upload_pdf())

    assert response.status_code == 200
    assert response.json()["passages"][1] == {
        "number": 2,
        "text": "Either party may terminate on notice.",
        "page_number": 2,
    }

def test_pdf_draft_uses_all_extracted_passages_and_one_approved_edit(contract_pdf: Path) -> None:
    async def export() -> Response:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            return await client.post(
                "/documents/draft",
                data={
                    "passage_number": "1",
                    "original_text": "Payment is due within 30 days.",
                    "decision": "edit",
                    "approved_text": "Payment is due within 45 days.",
                },
                files={"file": (contract_pdf.name, contract_pdf.read_bytes())},
            )

    response = asyncio.run(export())

    assert response.status_code == 200
    assert [p.text for p in Document(BytesIO(response.content)).paragraphs] == [
        "Payment is due within 45 days.",
        "Either party may terminate on notice.",
    ]
