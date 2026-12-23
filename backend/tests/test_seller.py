"""Exercise the Seller Agent with a mocked hosted model."""

import json
from unittest.mock import Mock

import pytest

from madhyastha.agents.seller import (
    SELLER_SYSTEM_PROMPT,
    SellerAgent,
    SellerRequest,
    SellerResponse,
)


@pytest.mark.parametrize("has_constraint", [False, True])
def test_seller_sends_its_own_prompt_and_enforces_review(has_constraint: bool) -> None:
    request = SellerRequest(
        original_clause="Supplier liability is unlimited.",
        clause_category="limitation of liability",
        preferred_terms=["Cap liability at six months of fees."],
        hard_constraints=["The Seller must have a liability cap."] if has_constraint else [],
    )
    model = Mock()
    invoke = model.with_structured_output.return_value.invoke
    invoke.return_value = {
        "parsed": {
            "decision": "counter",
            "proposed_clause": "Supplier liability is capped at six months of fees.",
            "reason": "A cap limits the Seller's exposure.",
            "identified_risks": ["Unlimited liability."],
            "requires_human_review": False,
        }
    }

    response = SellerAgent(model).analyze(request)

    model.with_structured_output.assert_called_once_with(
        SellerResponse, method="json_schema", strict=True, include_raw=True
    )
    messages = invoke.call_args.args[0]
    assert messages[0] == ("system", SELLER_SYSTEM_PROMPT)
    assert json.loads(messages[1][1]) == request.model_dump()
    assert response.proposed_clause == invoke.return_value["parsed"]["proposed_clause"]
    assert response.decision == ("escalate" if has_constraint else "counter")
    assert response.requires_human_review is True
    if has_constraint:
        assert "Seller's hard constraints" in response.reason
