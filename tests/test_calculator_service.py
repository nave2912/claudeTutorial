"""
Tests for the Calculator microservice.

Two layers are tested deliberately:
1. `compute()` directly -- pure business logic, no HTTP involved.
2. The FastAPI endpoint via TestClient -- verifies routing, validation,
   and HTTP status codes behave as documented.
"""

import pytest
from fastapi.testclient import TestClient

from src.core.exceptions import ValidationError
from src.tools.calculator.service import app, compute


class TestComputeFunction:
    """Pure unit tests for the business logic, isolated from FastAPI entirely."""

    def test_add(self):
        assert compute("add", 2, 3) == 5

    def test_subtract(self):
        assert compute("subtract", 5, 3) == 2

    def test_multiply(self):
        assert compute("multiply", 4, 3) == 12

    def test_divide(self):
        assert compute("divide", 10, 2) == 5

    def test_divide_by_zero_raises_validation_error(self):
        with pytest.raises(ValidationError):
            compute("divide", 10, 0)


class TestCalculatorEndpoint:
    """Integration-style tests hitting the actual HTTP endpoint in-process."""

    client = TestClient(app)

    def test_health_check(self):
        response = self.client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_calculate_add(self):
        response = self.client.post("/calculate", json={"operation": "add", "a": 2, "b": 3})
        assert response.status_code == 200
        assert response.json()["result"] == 5

    def test_calculate_divide_by_zero_returns_400(self):
        response = self.client.post("/calculate", json={"operation": "divide", "a": 1, "b": 0})
        assert response.status_code == 400
        assert "divide by zero" in response.json()["detail"].lower()

    def test_calculate_invalid_operation_returns_422(self):
        # Pydantic rejects unknown operations before our code ever runs.
        response = self.client.post("/calculate", json={"operation": "modulo", "a": 1, "b": 2})
        assert response.status_code == 422

    def test_calculate_missing_field_returns_422(self):
        response = self.client.post("/calculate", json={"operation": "add", "a": 1})
        assert response.status_code == 422
