"""Run a Buyer Agent example using a synthetic limitation-of-liability clause."""

import sys

from pydantic import ValidationError

from madhyastha.agents.buyer import BuyerAgent, BuyerAgentError, BuyerRequest
from madhyastha.config import Settings


def main() -> int:
    request = BuyerRequest(
        original_clause=(
            "Supplier's aggregate liability under this Agreement will not exceed "
            "the fees paid by Buyer in the preceding three months."
        ),
        clause_category="limitation of liability",
        preferred_terms=[
            "Base the general cap on fees paid or payable over twelve months.",
            "Seek exceptions to the cap for confidentiality breaches and IP indemnity.",
        ],
        contract_context="Buyer is procuring a hosted software service.",
    )
    try:
        response = BuyerAgent.from_settings(Settings()).analyze(request)
    except BuyerAgentError as exc:
        print(f"Buyer demo: {exc}", file=sys.stderr)
        return 1
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors())
        print(f"Buyer demo: check configuration fields: {fields}.", file=sys.stderr)
        return 1

    print(response.model_dump_json(indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
