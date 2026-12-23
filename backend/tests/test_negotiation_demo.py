"""Verify that both live proposal slots feed the Arbiter in one round."""

from unittest.mock import patch

import pytest

from madhyastha.agents.arbiter import ArbiterResponse
from madhyastha.agents.buyer import BuyerResponse
from madhyastha.agents.seller import SellerResponse
from madhyastha.config import Settings
from madhyastha.negotiation_demo import main, run_demo


def test_arbiter_gets_both_agents_actual_responses() -> None:
    settings = Settings(_env_file=None)
    with (
        patch("madhyastha.negotiation_demo.BuyerAgent") as buyer_class,
        patch("madhyastha.negotiation_demo.SellerAgent") as seller_class,
        patch("madhyastha.negotiation_demo.ArbiterAgent") as arbiter_class,
    ):
        buyer = buyer_class.from_settings.return_value
        seller = seller_class.from_settings.return_value
        arbiter = arbiter_class.from_settings.return_value
        buyer.analyze.return_value = BuyerResponse(
            decision="counter",
            proposed_clause="Cap liability at twelve months of fees.",
            reason="The Buyer wants more recovery.",
            identified_risks=[],
            requires_human_review=True,
        )
        seller.analyze.return_value = SellerResponse(
            decision="accept",
            proposed_clause="Keep the three-month cap.",
            reason="The Seller wants to limit its exposure.",
            identified_risks=[],
            requires_human_review=True,
        )
        arbiter.analyze.return_value = ArbiterResponse(
            decision="escalate",
            proposed_clause="Tentative cap of six months of fees.",
            reason="The parties have different positions.",
            identified_risks=[],
            requires_human_review=True,
        )

        results = run_demo(settings)

    buyer_request = buyer.analyze.call_args.args[0]
    seller_request = seller.analyze.call_args.args[0]
    arbiter_request = arbiter.analyze.call_args.args[0]
    assert buyer_request.original_clause == seller_request.original_clause == arbiter_request.original_clause
    assert arbiter_request.buyer_position.proposed_clause == results["buyer"].proposed_clause
    assert arbiter_request.buyer_position.reason == results["buyer"].reason
    assert arbiter_request.seller_position.proposed_clause == results["seller"].proposed_clause
    assert arbiter_request.seller_position.reason == results["seller"].reason
    assert arbiter_request.seller_position.decision == results["seller"].decision
    assert results["arbiter"] == arbiter.analyze.return_value

def test_interactive_demo_uses_entered_clause_and_preferences() -> None:
    answers = [
        "Payment is due within 30 days.",
        " payment ",
        "45 days | pay by bank transfer",
        "14 days",
        " ",
    ]
    with (
        patch("builtins.input", side_effect=answers),
        patch("madhyastha.negotiation_demo.Settings"),
        patch("madhyastha.negotiation_demo.run_demo", return_value={}) as run,
    ):
        assert main(["--interactive"]) == 0

    entered = run.call_args.args[1]
    assert entered.original_clause == answers[0]
    assert entered.category == "payment"
    assert entered.context is None
    assert entered.buyer_preferences == ["45 days", "pay by bank transfer"]
    assert entered.seller_preferences == ["14 days"]


def test_interactive_demo_cancels_on_eof(capsys: pytest.CaptureFixture[str]) -> None:
    with (
        patch("builtins.input", side_effect=EOFError),
        patch("madhyastha.negotiation_demo.Settings"),
        patch("madhyastha.negotiation_demo.run_demo") as run,
    ):
        assert main(["--interactive"]) == 1

    run.assert_not_called()
    assert "canceled" in capsys.readouterr().err
