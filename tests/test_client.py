"""Tests for the SmartPDU client using an in-memory requests mock adapter."""

from __future__ import annotations

import json
from urllib.parse import urlsplit

import pytest
import requests
from requests.adapters import BaseAdapter
from requests.models import PreparedRequest, Response

from kentix_smartpdu import (
    AuthenticationError,
    NotFoundError,
    SmartPDU,
    SwitchMode,
    ValidationError,
)

BASE_URL = "https://192.168.100.226"
TOKEN = "test-token"


class _MockAdapter(BaseAdapter):
    """A requests transport adapter that delegates to a Python handler."""

    def __init__(self, handler) -> None:
        super().__init__()
        self._handler = handler

    def send(self, request: PreparedRequest, **kwargs) -> Response:  # noqa: D102
        return self._handler(request)

    def close(self) -> None:  # noqa: D102
        pass


def make_response(
    request: PreparedRequest, status_code: int, json_body=None
) -> Response:
    response = Response()
    response.status_code = status_code
    response.request = request
    response.url = request.url or ""
    if json_body is not None:
        response._content = json.dumps(json_body).encode()
        response.headers["Content-Type"] = "application/json"
    else:
        response._content = b""
    return response


def make_client(handler) -> SmartPDU:
    session = requests.Session()
    adapter = _MockAdapter(handler)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return SmartPDU(BASE_URL, TOKEN, session=session)


def path_of(request: PreparedRequest) -> str:
    return urlsplit(request.url).path


def assert_auth_headers(request: PreparedRequest) -> None:
    assert request.headers["Authorization"] == f"Bearer {TOKEN}"
    assert request.headers["Accept"] == "application/json"


def test_get_names() -> None:
    def handler(request: PreparedRequest) -> Response:
        assert request.method == "GET"
        assert path_of(request) == "/api/powermanagers/names"
        assert_auth_headers(request)
        return make_response(
            request, 200, [{"id": 0, "name": "KentixPDU", "type": 109}]
        )

    with make_client(handler) as client:
        names = client.get_names()

    assert len(names) == 1
    assert names[0].id == 0
    assert names[0].name == "KentixPDU"
    assert names[0].type == 109


def test_list() -> None:
    def handler(request: PreparedRequest) -> Response:
        assert path_of(request) == "/api/powermanagers"
        return make_response(
            request,
            200,
            {
                "data": [
                    {
                        "id": 2,
                        "name": "KentixPDU",
                        "type": 109,
                        "is_active": True,
                        "address": "192.168.100.226",
                        "group_id": 1,
                    }
                ],
                "links": {"first": None, "last": None, "prev": None, "next": None},
                "meta": {"current_page": 1, "per_page": 25, "total": 1},
            },
        )

    with make_client(handler) as client:
        result = client.list()

    assert len(result) == 1
    assert list(result)[0].address == "192.168.100.226"
    assert result.meta.total == 1


def test_get_detail() -> None:
    def handler(request: PreparedRequest) -> Response:
        assert path_of(request) == "/api/powermanagers/2"
        return make_response(
            request,
            200,
            {
                "id": 2,
                "name": "KentixPDU",
                "type": 109,
                "group_id": 1,
                "is_active": True,
                "address": "192.168.100.226",
                "supplyline": "ab",
            },
        )

    with make_client(handler) as client:
        detail = client.get(2)

    assert detail.id == 2
    assert detail.supplyline == "ab"
    assert detail.raw["address"] == "192.168.100.226"


def test_get_overview() -> None:
    def handler(request: PreparedRequest) -> Response:
        assert path_of(request) == "/api/powermanagers/1/overview"
        return make_response(
            request,
            200,
            {
                "width": 2,
                "height": 27,
                "phases": [
                    {
                        "id": 3,
                        "number": 1,
                        "name": "L1",
                        "status": "ok",
                        "voltage": {
                            "assignment": "always-active",
                            "value": "230.1",
                            "status": "ok",
                        },
                    }
                ],
                "outlets": [
                    {
                        "id": 126,
                        "name": "3-16",
                        "status": "ok",
                        "is_switchable": True,
                        "is_on": False,
                    }
                ],
                "units": {"voltage": "V"},
            },
        )

    with make_client(handler) as client:
        overview = client.get_overview(1)

    assert overview.width == 2
    assert overview.phases[0].name == "L1"
    assert overview.phases[0].sensors["voltage"].value == "230.1"
    assert overview.outlets[0].id == 126
    assert overview.outlets[0].is_switchable is True
    assert overview.units["voltage"] == "V"


def test_get_outlet() -> None:
    def handler(request: PreparedRequest) -> Response:
        assert path_of(request) == "/api/outlets/126"
        return make_response(
            request, 200, {"id": 126, "name": "1-1", "switch_dual": False}
        )

    with make_client(handler) as client:
        outlet = client.get_outlet(126)

    assert outlet.id == 126
    assert outlet.switch_dual is False


def test_switch_outlet_minimal() -> None:
    captured: dict = {}

    def handler(request: PreparedRequest) -> Response:
        assert request.method == "PUT"
        assert path_of(request) == "/api/outlets/126/switch"
        captured["body"] = json.loads(request.body)
        return make_response(request, 204)

    with make_client(handler) as client:
        result = client.switch_outlet(126, SwitchMode.ON)

    assert result is None
    assert captured["body"] == [{"mode": "on"}]


def test_switch_outlet_full() -> None:
    captured: dict = {}

    def handler(request: PreparedRequest) -> Response:
        captured["body"] = json.loads(request.body)
        return make_response(request, 204)

    with make_client(handler) as client:
        client.switch_outlet(126, "off", duration=5, delay=2, dual=True)

    assert captured["body"] == [
        {"mode": "off", "duration": 5, "delay": 2, "dual": True}
    ]


def test_authentication_error() -> None:
    def handler(request: PreparedRequest) -> Response:
        return make_response(request, 401)

    with make_client(handler) as client:
        with pytest.raises(AuthenticationError) as exc:
            client.get_names()

    assert exc.value.status_code == 401


def test_not_found_error() -> None:
    def handler(request: PreparedRequest) -> Response:
        return make_response(request, 404)

    with make_client(handler) as client:
        with pytest.raises(NotFoundError):
            client.get(999)


def test_validation_error() -> None:
    def handler(request: PreparedRequest) -> Response:
        return make_response(
            request,
            422,
            {
                "message": "The field must not be empty.",
                "errors": {"mode": ["The field must not be empty."]},
            },
        )

    with make_client(handler) as client:
        with pytest.raises(ValidationError) as exc:
            client.switch_outlet(126, SwitchMode.ON)

    assert exc.value.errors == {"mode": ["The field must not be empty."]}
    assert exc.value.message == "The field must not be empty."


def test_invalid_switch_mode() -> None:
    def handler(request: PreparedRequest) -> Response:  # pragma: no cover
        return make_response(request, 204)

    with make_client(handler) as client:
        with pytest.raises(ValueError):
            client.switch_outlet(126, "invalid-mode")
