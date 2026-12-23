"""Run a Seller Agent example using a synthetic limitation-of-liability clause."""

import sys

from pydantic import ValidationError

from madhyastha.agents.seller import SellerAgent, SellerAgentError, SellerRequest
from madhyastha.config import Settings


def main() -> int:
    request = SellerRequest(
        original_clause=(
            "Supplier's aggregate liability under this Agreement will not exceed "
            "the fees paid or payable by Buyer in the preceding twelve months."
        ),
        clause_category="limitation of liability",
        preferred_terms=[
            "Base the general cap on fees paid over six months.",
            "Keep a single general cap where commercially acceptable.",
        ],
        contract_context="Seller supplies a hosted software service.",
    )
    try:
        response = SellerAgent.from_settings(Settings()).analyze(request)
    except SellerAgentError as exc:
        print(f"Seller demo: {exc}", file=sys.stderr)
        return 1
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors())
        print(f"Seller demo: check configuration fields: {fields}.", file=sys.stderr)
        return 1

    print(response.model_dump_json(indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
