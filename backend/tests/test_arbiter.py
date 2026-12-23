"""Test compromise and escalation using a mocked model."""

import json
from unittest.mock import Mock

import pytest

from madhyastha.agents.arbiter import (
    ARBITER_SYSTEM_PROMPT,
    ArbiterAgent,
    ArbiterRequest,
    ArbiterResponse,
    NegotiationPosition,
)


@pytest.mark.parametrize(
    ("hard_constraints", "model_decision", "expected_decision"),
    [
        ([], "counter", "counter"),
        ([], "escalate", "escalate"),
        (["Buyer requires twelve months. Seller accepts at most six."], "counter", "escalate"),
    ],
)
def test_arbiter_compares_both_positions_and_requires_review(
    hard_constraints: list[str], model_decision: str, expected_decision: str
) -> None:
    request = ArbiterRequest(
        original_clause="Supplier liability is capped at twelve months of fees.",
        clause_category="limitation of liability",
        buyer_position=NegotiationPosition(
            proposed_clause="Supplier liability is capped at twelve months of fees.",
            reason="Buyer wants a higher cap.",
        ),
        seller_position=NegotiationPosition(
            proposed_clause="Supplier liability is capped at six months of fees.",
            reason="Seller wants a lower cap.",
        ),
        hard_constraints=hard_constraints,
    )
    model = Mock()
    invoke = model.with_structured_output.return_value.invoke
    invoke.return_value = {
        "parsed": {
            "decision": model_decision,
            "proposed_clause": "Supplier liability is capped at nine months of fees.",
            "reason": "The parties proposed different caps.",
            "identified_risks": ["The proposed caps offer different levels of recovery."],
            "requires_human_review": False,
        }
    }

    response = ArbiterAgent(model).analyze(request)

    model.with_structured_output.assert_called_once_with(
        ArbiterResponse, method="json_schema", strict=True, include_raw=True
    )
    messages = invoke.call_args.args[0]
    assert messages[0] == ("system", ARBITER_SYSTEM_PROMPT)
    assert json.loads(messages[1][1]) == request.model_dump()
    assert response.decision == expected_decision
    assert response.requires_human_review is True
    if hard_constraints:
        assert "parties' hard constraints" in response.reason
