"""Run the Arbiter on two synthetic limitation-of-liability proposals."""

import sys

from pydantic import ValidationError

from madhyastha.agents.arbiter import ArbiterAgent, ArbiterRequest, NegotiationPosition
from madhyastha.agents.clause_review import ClauseAgentError
from madhyastha.config import Settings


def main() -> int:
    clause = (
        "Supplier's aggregate liability under this Agreement will not exceed "
        "the fees paid or payable by Buyer in the preceding {period} months."
    )
    request = ArbiterRequest(
        original_clause=clause.format(period="twelve"),
        clause_category="limitation of liability",
        buyer_position=NegotiationPosition(
            proposed_clause=clause.format(period="twelve"),
            reason="The Buyer wants a full year of fees available for recovery.",
        ),
        seller_position=NegotiationPosition(
            proposed_clause=clause.format(period="six"),
            reason="The Seller wants to limit its liability to six months of fees.",
        ),
        contract_context="The Seller supplies a hosted software service.",
    )
    try:
        response = ArbiterAgent.from_settings(Settings()).analyze(request)
    except ClauseAgentError as exc:
        print(f"Arbiter demo: {exc}", file=sys.stderr)
        return 1
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors())
        print(f"Arbiter demo: check configuration fields: {fields}.", file=sys.stderr)
        return 1

    print(response.model_dump_json(indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
