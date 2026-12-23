"""Run one negotiation round on a synthetic contract clause."""

import json
import sys

from pydantic import ValidationError

from madhyastha.agents.arbiter import ArbiterAgent, ArbiterRequest, NegotiationPosition
from madhyastha.agents.buyer import BuyerAgent, BuyerRequest
from madhyastha.agents.clause_review import ClauseAgentError, ClauseResponse
from madhyastha.agents.seller import SellerAgent, SellerRequest
from madhyastha.config import Settings


def run_demo(settings: Settings) -> dict[str, ClauseResponse]:
    original_clause = (
        "Supplier's aggregate liability under this Agreement will not exceed "
        "the fees paid or payable by Buyer in the preceding three months."
    )
    category = "limitation of liability"
    context = "The Seller provides a hosted software service to the Buyer."

    buyer = BuyerAgent.from_settings(settings).analyze(
        BuyerRequest(
            original_clause=original_clause,
            clause_category=category,
            contract_context=context,
            preferred_terms=["Cap liability at twelve months of fees."],
        )
    )
    seller = SellerAgent.from_settings(settings).analyze(
        SellerRequest(
            original_clause=original_clause,
            clause_category=category,
            contract_context=context,
            preferred_terms=["Keep the liability cap at three months of fees."],
        )
    )
    arbiter = ArbiterAgent.from_settings(settings).analyze(
        ArbiterRequest(
            original_clause=original_clause,
            clause_category=category,
            contract_context=context,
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


def main() -> int:
    try:
        results = run_demo(Settings())
    except ClauseAgentError as exc:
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
