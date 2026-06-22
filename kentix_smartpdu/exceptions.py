"""Exceptions raised by the Kentix SmartPDU SDK."""

from __future__ import annotations

from typing import Any

class KentixError(Exception):
    """Base class for every error raised by this SDK."""

class KentixAPIError(KentixError):
    """Raised when the SmartAPI returns an unsuccessful HTTP status code.

    Attributes:
        status_code: The HTTP status code returned by the API.
        message: A human readable error message (taken from the response body
            when available, otherwise a generic description).
        errors: The per-field validation errors returned on ``422`` responses.
        payload: The raw decoded JSON body, when one was returned.
    """
    def __init__(
        self,
        status_code: int,
        message: str | None = None,
        *,
        errors: dict[str, list[str]] | None = None,
        payload: Any | None = None,
    ) -> None:
        self.status_code = status_code
        self.message = message or f"HTTP {status_code}"
        self.errors = errors or {}
        self.payload = payload

        super().__init__(f"[{status_code}] {self.message}")

class AuthenticationError(KentixAPIError):
    """Raised on ``401`` responses (missing or invalid bearer token)."""

class NotFoundError(KentixAPIError):
    """Raised on ``404`` responses (the requested resource does not exist)."""

class ValidationError(KentixAPIError):
    """Raised on ``422`` responses (semantically invalid request)."""

class ServerError(KentixAPIError):
    """Raised on ``5xx`` responses (device side error)."""
