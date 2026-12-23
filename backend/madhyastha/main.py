"""FastAPI entry point for the Madhyastha backend."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


app = FastAPI(title="Madhyastha API")


@app.get("/health", tags=["health"])
async def health() -> HealthResponse:
    """Report that the API process is responding."""
    return HealthResponse()
