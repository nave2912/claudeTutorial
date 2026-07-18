"""
Custom exception hierarchy.

Why this exists:
- Using specific exception types (instead of raising generic Exception/ValueError
  everywhere) lets callers catch exactly what they expect and lets us return
  the right HTTP status codes / error messages at each boundary (tool service,
  tool client, agent).
- Everything inherits from AppError so a top-level handler can catch "anything
  our own system raised" separately from unexpected third-party errors.
"""


class AppError(Exception):
    """Base class for all application-raised errors."""


class ValidationError(AppError):
    """Raised when input data fails business-rule validation (e.g. divide by zero)."""


class ToolExecutionError(AppError):
    """Raised when a tool service returns an error response for a valid request."""


class ServiceUnavailableError(AppError):
    """Raised when a tool service cannot be reached (network error, timeout, non-2xx)."""


class AgentError(AppError):
    """Raised when an agent fails to produce a response (e.g. LLM call failure)."""
