"""
Tests for CalculatorToolClient.

We use httpx.MockTransport to simulate the calculator service's HTTP responses.
This keeps these tests fast and hermetic (no real server, no real network) while
still exercising the exact same request/response handling code path used in
production.
"""

import httpx
import pytest

from src.core.exceptions import ServiceUnavailableError, ValidationError
from src.tools.calculator.client import CalculatorToolClient


def make_client(handler) -> CalculatorToolClient:
    transport = httpx.MockTransport(handler)
    return CalculatorToolClient(base_url="http://testserver", max_retries=1, transport=transport)


@pytest.mark.asyncio
async def test_successful_calculation():
    def handler(request: httpx.Request) -> httpx.Response:
        payload = request.read()
        assert request.url.path == "/calculate"
        return httpx.Response(200, json={"operation": "add", "a": 2, "b": 3, "result": 5})

    client = make_client(handler)
    result = await client.call(operation="add", a=2, b=3)
    assert result["result"] == 5


@pytest.mark.asyncio
async def test_service_validation_error_raises_validation_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"detail": "Cannot divide by zero."})

    client = make_client(handler)
    with pytest.raises(ValidationError):
        await client.call(operation="divide", a=1, b=0)


@pytest.mark.asyncio
async def test_local_validation_rejects_bad_input_before_network_call():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={})

    client = make_client(handler)
    with pytest.raises(Exception):  # pydantic ValidationError from schema.model_validate
        await client.call(operation="not_an_operation", a=1, b=2)
    assert calls == []  # confirms no HTTP call was attempted


@pytest.mark.asyncio
async def test_repeated_server_errors_raise_service_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    client = make_client(handler)
    with pytest.raises(ServiceUnavailableError):
        await client.call(operation="add", a=1, b=2)


@pytest.mark.asyncio
async def test_network_error_raises_service_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = make_client(handler)
    with pytest.raises(ServiceUnavailableError):
        await client.call(operation="add", a=1, b=2)
