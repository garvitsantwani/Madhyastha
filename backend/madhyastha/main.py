"""FastAPI entry point for the Madhyastha backend."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from madhyastha.document_api import router as document_router
from madhyastha.negotiation_api import router as negotiation_router


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


app = FastAPI(title="Madhyastha API")
app.include_router(document_router)
app.include_router(negotiation_router)


@app.get("/health", tags=["health"])
async def health() -> HealthResponse:
    """Report that the API process is responding."""
    return HealthResponse()
