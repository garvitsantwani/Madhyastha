"""Run one negotiation round on a sample or user-supplied clause."""

import argparse
import json
import sys
from pathlib import Path

from pydantic import BaseModel, ValidationError

from madhyastha.agents.arbiter import ArbiterAgent, ArbiterRequest, NegotiationPosition
from madhyastha.agents.buyer import BuyerAgent, BuyerRequest
from madhyastha.agents.clause_review import ClauseAgentError, ClauseResponse
from madhyastha.agents.seller import SellerAgent, SellerRequest
from madhyastha.config import NonEmptyText, Settings
from madhyastha.document_intake import (
    DocumentIntakeError,
    read_docx_paragraphs,
    read_pdf_passages,
)


class NegotiationInput(BaseModel):
    original_clause: str
    category: NonEmptyText
    context: NonEmptyText | None = None
    buyer_preferences: list[NonEmptyText]
    seller_preferences: list[NonEmptyText]


def sample_input() -> NegotiationInput:
    return NegotiationInput(
        original_clause=(
            "Supplier's aggregate liability under this Agreement will not exceed "
            "the fees paid or payable by Buyer in the preceding three months."
        ),
        category="limitation of liability",
        context="The Seller provides a hosted software service to the Buyer.",
        buyer_preferences=["Cap liability at twelve months of fees."],
        seller_preferences=["Keep the liability cap at three months of fees."],
    )


def read_terminal_input(original_clause: str | None = None) -> NegotiationInput:
    print("The selected clause and preferences will be sent to the configured model provider.")
    if original_clause is None:
        original_clause = input("Paste one contract clause on a single line: ")
    category = input("Clause category (for example, payment): ")
    buyer = input("Buyer preferences (separate with |, or press Enter to skip): ")
    seller = input("Seller preferences (separate with |, or press Enter to skip): ")
    context = input("Optional context: ").strip()

    return NegotiationInput(
        original_clause=original_clause,
        category=category,
        context=context or None,
        buyer_preferences=[term.strip() for term in buyer.split("|") if term.strip()],
        seller_preferences=[term.strip() for term in seller.split("|") if term.strip()],
    )


def choose_passage(passages: list[str], page_numbers: list[int] | None = None) -> str:
    label = "Passage" if page_numbers is not None else "Paragraph"
    for number, text in enumerate(passages, start=1):
        page = f" (page {page_numbers[number - 1]})" if page_numbers is not None else ""
        print(f"{number}.{page} {text}")
    try:
        choice = int(input(f"{label} number to negotiate: "))
    except ValueError:
        raise DocumentIntakeError(f"Enter a valid {label.lower()} number.") from None
    if not 1 <= choice <= len(passages):
        raise DocumentIntakeError(f"Choose a {label.lower()} from 1 to {len(passages)}.")
    return passages[choice - 1]


def run_demo(
    settings: Settings, negotiation: NegotiationInput | None = None
) -> dict[str, ClauseResponse]:
    negotiation = negotiation or sample_input()
    buyer = BuyerAgent.from_settings(settings).analyze(
        BuyerRequest(
            original_clause=negotiation.original_clause,
            clause_category=negotiation.category,
            contract_context=negotiation.context,
            preferred_terms=negotiation.buyer_preferences,
        )
    )
    seller = SellerAgent.from_settings(settings).analyze(
        SellerRequest(
            original_clause=negotiation.original_clause,
            clause_category=negotiation.category,
            contract_context=negotiation.context,
            preferred_terms=negotiation.seller_preferences,
        )
    )
    arbiter = ArbiterAgent.from_settings(settings).analyze(
        ArbiterRequest(
            original_clause=negotiation.original_clause,
            clause_category=negotiation.category,
            contract_context=negotiation.context,
            buyer_position=NegotiationPosition(
                proposed_clause=buyer.proposed_clause,
                reason=buyer.reason,
                decision=buyer.decision,
            ),
            seller_position=NegotiationPosition(
                proposed_clause=seller.proposed_clause,
                reason=seller.reason,
                decision=seller.decision,
            ),
        )
    )
    return {"buyer": buyer, "seller": seller, "arbiter": arbiter}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument(
        "--interactive", action="store_true", help="Enter your own clause and preferences."
    )
    inputs.add_argument("--docx", type=Path, help="Choose a paragraph from a Word contract.")
    inputs.add_argument("--pdf", type=Path, help="Choose a passage from a text-based PDF.")
    options = parser.parse_args(argv)

    try:
        settings = Settings()
        negotiation = None
        if options.docx:
            negotiation = read_terminal_input(choose_passage(read_docx_paragraphs(options.docx)))
        elif options.pdf:
            passages = read_pdf_passages(options.pdf)
            negotiation = read_terminal_input(
                choose_passage(
                    [text for _, text in passages],
                    page_numbers=[page for page, _ in passages],
                )
            )
        elif options.interactive:
            negotiation = read_terminal_input()
        results = run_demo(settings, negotiation)
    except (EOFError, KeyboardInterrupt):
        print("\nNegotiation demo canceled.", file=sys.stderr)
        return 1
    except (ClauseAgentError, DocumentIntakeError) as exc:
        print(f"Negotiation demo: {exc}", file=sys.stderr)
        return 1
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors())
        print(f"Negotiation demo: check configuration or input fields: {fields}.", file=sys.stderr)
        return 1

    print(json.dumps({role: result.model_dump() for role, result in results.items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
