"""Python SDK for the Kentix SmartPDU endpoints of the Kentix SmartAPI."""

from __future__ import annotations

from .client import SmartPDU
from .exceptions import (
    AuthenticationError,
    KentixAPIError,
    KentixError,
    NotFoundError,
    ServerError,
    ValidationError,
)
from .models import (
    Outlet,
    OverviewOutlet,
    PageMeta,
    Phase,
    Sensor,
    SmartPDUDetail,
    SmartPDUList,
    SmartPDUName,
    SmartPDUOverview,
    SmartPDUSummary,
    Status,
    SwitchMode,
)

__version__ = "0.1.0"

__all__ = [
    "SmartPDU",
    # exceptions
    "KentixError",
    "KentixAPIError",
    "AuthenticationError",
    "NotFoundError",
    "ValidationError",
    "ServerError",
    # models
    "SmartPDUName",
    "SmartPDUSummary",
    "SmartPDUList",
    "PageMeta",
    "SmartPDUDetail",
    "SmartPDUOverview",
    "Phase",
    "Sensor",
    "Outlet",
    "OverviewOutlet",
    "Status",
    "SwitchMode",
]
