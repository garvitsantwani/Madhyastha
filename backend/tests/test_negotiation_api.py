"""Verify the browser negotiation endpoint without calling the model."""

import asyncio
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient, Response

from madhyastha.agents.clause_review import ClauseResponse
from madhyastha.main import app


async def submit(clause: str) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        return await client.post(
            "/negotiations/run",
            json={
                "original_clause": clause,
                "category": "payment",
                "buyer_preferences": ["45 days"],
                "seller_preferences": ["20 days"],
            },
        )


def test_negotiation_uses_uploaded_clause_and_returns_all_roles() -> None:
    clause = "Buyer pays undisputed invoices within 30 days."
    result = ClauseResponse(
        decision="accept",
        proposed_clause=clause,
        reason="The original term is workable.",
        identified_risks=[],
        requires_human_review=True,
    )
    with (
        patch("madhyastha.negotiation_api.Settings"),
        patch(
            "madhyastha.negotiation_api.run_negotiation",
            return_value=dict.fromkeys(("buyer", "seller", "arbiter"), result),
        ) as run,
    ):
        response = asyncio.run(submit(clause))

    assert response.status_code == 200
    assert set(response.json()) == {"buyer", "seller", "arbiter"}
    assert response.json()["arbiter"]["requires_human_review"] is True
    assert run.call_args.args[1].original_clause == clause
    assert run.call_args.args[1].buyer_preferences == ["45 days"]


def test_negotiation_rejects_blank_clause_before_invoking_agents() -> None:
    with patch("madhyastha.negotiation_api.run_negotiation") as run:
        response = asyncio.run(submit(" "))

    assert response.status_code == 422
    run.assert_not_called()
