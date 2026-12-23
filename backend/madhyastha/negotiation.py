"""Run a single negotiation round on a selected clause."""

from pydantic import BaseModel, field_validator

from madhyastha.agents.arbiter import ArbiterAgent, ArbiterRequest, NegotiationPosition
from madhyastha.agents.buyer import BuyerAgent, BuyerRequest
from madhyastha.agents.clause_review import ClauseResponse
from madhyastha.agents.seller import SellerAgent, SellerRequest
from madhyastha.config import NonEmptyText, Settings


class NegotiationInput(BaseModel):
    original_clause: str
    category: NonEmptyText
    context: NonEmptyText | None = None
    buyer_preferences: list[NonEmptyText]
    seller_preferences: list[NonEmptyText]

    @field_validator("original_clause")
    @classmethod
    def require_clause(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Enter a clause to review.")
        return value


def run_negotiation(
    settings: Settings, negotiation: NegotiationInput
) -> dict[str, ClauseResponse]:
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
