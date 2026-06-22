"""HTTP client for the Kentix SmartPDU endpoints of the Kentix SmartAPI."""

from __future__ import annotations

from typing import Any

import requests

from .exceptions import (
    AuthenticationError,
    KentixAPIError,
    NotFoundError,
    ServerError,
    ValidationError,
)
from .models import (
    Outlet,
    SmartPDUDetail,
    SmartPDUList,
    SmartPDUName,
    SmartPDUOverview,
    SwitchMode,
)

__all__ = ["SmartPDU"]

DEFAULT_TIMEOUT = 10.0

_EXCEPTION_BY_STATUS: dict[int, type[KentixAPIError]] = {
    401: AuthenticationError,
    404: NotFoundError,
    422: ValidationError,
}


class SmartPDU:
    """Client for interacting with a Kentix SmartPDU.

    The client only exposes the SmartPDU related operations of the Kentix
    SmartAPI:

    * :meth:`get_names`     – ``GET  /api/powermanagers/names``
    * :meth:`list`          – ``GET  /api/powermanagers``
    * :meth:`get`           – ``GET  /api/powermanagers/{id}``
    * :meth:`get_overview`  – ``GET  /api/powermanagers/{id}/overview``
    * :meth:`get_outlet`    – ``GET  /api/outlets/{id}``
    * :meth:`switch_outlet` – ``PUT  /api/outlets/{id}/switch``

    Example::

        from kentix_smartpdu import SmartPDU, SwitchMode

        with SmartPDU("https://192.168.100.226", token="…", verify_ssl=False) as pdu:
            for name in pdu.get_names():
                print(name.id, name.name)
            pdu.switch_outlet(126, SwitchMode.TOGGLE)

    Args:
        base_url: Base URL of the SmartPDU, e.g. ``https://192.168.100.226``.
        token: Personal API bearer token (found in the user's profile).
        verify_ssl: Whether to verify the TLS certificate. Kentix devices ship
            with a self-signed certificate, so this often needs to be ``False``
            on a local network. Defaults to ``True``.
        timeout: Request timeout in seconds.
        session: An optional pre-configured :class:`requests.Session`. When
            supplied the caller owns the session's lifecycle (it is not closed
            by this client).
    """

    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        verify_ssl: bool = True,
        timeout: float = DEFAULT_TIMEOUT,
        session: requests.Session | None = None,
    ) -> None:
        if not base_url:
            raise ValueError("base_url is required")
        if not token:
            raise ValueError("token is required")

        self._base_url = base_url.rstrip("/")
        self._verify = verify_ssl
        self._timeout = timeout
        self._owns_session = session is None
        self._session = session or requests.Session()
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    def __enter__(self) -> "SmartPDU":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP session (if owned by this instance)."""
        if self._owns_session:
            self._session.close()

    def get_names(self) -> list[SmartPDUName]:
        """Return the shortened list of all SmartPDUs / PowerManagers."""
        data = self._request("GET", "/api/powermanagers/names")
        return [SmartPDUName.from_dict(item) for item in data]

    def list(self) -> SmartPDUList:
        """Return all SmartPDUs / PowerManagers the token has access to."""
        data = self._request("GET", "/api/powermanagers")
        return SmartPDUList.from_dict(data)

    def get(self, smartpdu_id: int | str) -> SmartPDUDetail:
        """Return the detailed configuration of a single SmartPDU."""
        data = self._request("GET", f"/api/powermanagers/{smartpdu_id}")
        return SmartPDUDetail.from_dict(data)

    def get_overview(self, smartpdu_id: int | str) -> SmartPDUOverview:
        """Return the supply overview (phases, fuses, outlets) of a SmartPDU."""
        data = self._request("GET", f"/api/powermanagers/{smartpdu_id}/overview")
        return SmartPDUOverview.from_dict(data)

    def get_outlet(self, outlet_id: int | str) -> Outlet:
        """Return a single outlet by its ID."""
        data = self._request("GET", f"/api/outlets/{outlet_id}")
        return Outlet.from_dict(data)

    def switch_outlet(
        self,
        outlet_id: int | str,
        mode: SwitchMode | str,
        *,
        duration: float | None = None,
        delay: float | None = None,
        dual: bool | None = None,
    ) -> None:
        """Switch an outlet on, off or toggle it.

        Args:
            outlet_id: ID of the outlet to switch.
            mode: Target state – ``on``, ``off`` or ``toggle``
                (see :class:`~kentix_smartpdu.SwitchMode`).
            duration: Time in seconds the outlet stays in the target state
                before reverting to its initial state. ``None`` means permanent;
                ``0`` makes the device ignore the command.
            delay: Time in seconds to wait before switching. ``None`` or ``0``
                switches immediately.
            dual: If ``True``, the mirrored outlet (on dual SmartPDUs / rack
                units) is switched synchronously.

        Returns ``None`` – the API answers with ``204 No Content`` on success.
        """
        command: dict[str, Any] = {"mode": SwitchMode(mode).value}
        if duration is not None:
            command["duration"] = duration
        if delay is not None:
            command["delay"] = delay
        if dual is not None:
            command["dual"] = dual

        # The endpoint expects a JSON array of command objects.
        self._request("PUT", f"/api/outlets/{outlet_id}/switch", json=[command])

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: Any | None = None,
    ) -> Any:
        url = f"{self._base_url}{path}"
        try:
            response = self._session.request(
                method,
                url,
                headers=self._headers,
                json=json,
                verify=self._verify,
                timeout=self._timeout,
            )
        except requests.RequestException as exc:  # network/connection failures
            raise KentixAPIError(0, f"Request failed: {exc}") from exc

        if response.ok:
            if response.status_code == 204 or not response.content:
                return None
            return response.json()

        self._raise_for_status(response)

    @staticmethod
    def _raise_for_status(response: requests.Response) -> Any:
        status = response.status_code
        message: str | None = None
        errors: dict[str, list[str]] | None = None
        payload: Any | None = None

        try:
            payload = response.json()
        except ValueError:
            payload = None

        if isinstance(payload, dict):
            message = payload.get("message")
            errors = payload.get("errors")

        exception = _EXCEPTION_BY_STATUS.get(status)
        
        if exception is None:
            exception = ServerError if 500 <= status < 600 else KentixAPIError
        
        raise exception(status, message, errors=errors, payload=payload)
