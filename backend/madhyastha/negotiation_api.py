"""API entry point for reviewing one clause."""

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from madhyastha.agents.clause_review import ClauseAgentError, ClauseResponse
from madhyastha.config import Settings
from madhyastha.negotiation import NegotiationInput, run_negotiation

router = APIRouter(prefix="/negotiations", tags=["negotiations"])


@router.post("/run")
def negotiate(negotiation: NegotiationInput) -> dict[str, ClauseResponse]:
    """Return the Buyer, Seller, and Arbiter recommendations."""
    try:
        settings = Settings()
    except ValidationError:
        raise HTTPException(status_code=503, detail="Check the server's LLM configuration.") from None
    try:
        return run_negotiation(settings, negotiation)
    except ClauseAgentError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
