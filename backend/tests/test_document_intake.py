"""Verify local Word extraction and selection without calling the model."""

from pathlib import Path
from unittest.mock import patch

import pytest
from docx import Document

from madhyastha.document_intake import DocumentIntakeError, read_docx_paragraphs
from madhyastha.negotiation_demo import main


@pytest.fixture
def contract(tmp_path: Path) -> Path:
    path = tmp_path / "Sample Contract.docx"
    document = Document()
    document.add_heading("Services Agreement", level=1)
    document.add_paragraph(" ")
    document.add_paragraph("Buyer pays undisputed invoices within 30 days.")
    document.add_table(rows=1, cols=1).cell(0, 0).text = "Table text"
    document.save(path)
    return path


def test_extracts_body_paragraphs_in_order(contract: Path) -> None:
    original = contract.read_bytes()

    assert read_docx_paragraphs(contract) == [
        "Services Agreement",
        "Buyer pays undisputed invoices within 30 days.",
    ]
    assert contract.read_bytes() == original


def test_invalid_word_file_has_a_readable_error(tmp_path: Path) -> None:
    corrupt = tmp_path / "Bad.docx"
    corrupt.write_bytes(b"not a Word document")

    with pytest.raises(DocumentIntakeError, match="valid Word document"):
        read_docx_paragraphs(corrupt)


def test_demo_passes_only_the_chosen_paragraph(
    contract: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with (
        patch("builtins.input", side_effect=["2", "payment", "45 days", "20 days", ""]),
        patch("madhyastha.negotiation_demo.Settings"),
        patch("madhyastha.negotiation_demo.run_demo", return_value={}) as run,
    ):
        assert main(["--docx", str(contract)]) == 0

    entered = run.call_args.args[1]
    assert entered.original_clause == "Buyer pays undisputed invoices within 30 days."
    assert entered.buyer_preferences == ["45 days"]
    assert entered.seller_preferences == ["20 days"]
    assert "1. Services Agreement" in capsys.readouterr().out


def test_invalid_selection_stops_before_negotiation(
    contract: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with (
        patch("builtins.input", return_value="0"),
        patch("madhyastha.negotiation_demo.Settings"),
        patch("madhyastha.negotiation_demo.run_demo") as run,
    ):
        assert main(["--docx", str(contract)]) == 1

    run.assert_not_called()
    assert "Choose a paragraph from 1 to 2." in capsys.readouterr().err
