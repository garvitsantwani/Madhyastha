"""Verify the health endpoint through the packaged ASGI application."""

import asyncio

from httpx import ASGITransport, AsyncClient, Response

from madhyastha.main import app


async def request_health() -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        return await client.get("/health")


def test_health_reports_ok() -> None:
    response = asyncio.run(request_health())

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
