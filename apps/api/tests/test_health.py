"""
Tests for the health check endpoint.

These are unit tests — no real database or Redis required.
The mock dependencies are injected via conftest.py fixtures.
"""

import pytest


@pytest.mark.asyncio
async def test_health_returns_200(client):
    """Health endpoint must always return HTTP 200."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health_response_shape(client):
    """Health response must include status, version, and services."""
    response = await client.get("/api/v1/health")
    body = response.json()

    assert "status" in body
    assert "version" in body
    assert "environment" in body
    assert "services" in body
    assert "database" in body["services"]
    assert "cache" in body["services"]


@pytest.mark.asyncio
async def test_health_status_ok_with_healthy_dependencies(client):
    """When DB and Redis are healthy, overall status must be 'ok'."""
    response = await client.get("/api/v1/health")
    body = response.json()

    # The mock dependencies in conftest simulate healthy services.
    assert body["status"] == "ok"
    assert body["services"]["database"] == "ok"
    assert body["services"]["cache"] == "ok"


@pytest.mark.asyncio
async def test_health_includes_request_id_header(client):
    """Every response must include an X-Request-Id header."""
    response = await client.get("/api/v1/health")
    assert "x-request-id" in response.headers
