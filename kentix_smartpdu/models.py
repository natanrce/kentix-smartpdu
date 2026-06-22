"""Typed response models for the Kentix SmartPDU SDK.

The models cover the fields documented in the Kentix SmartAPI OpenAPI schema for
the SmartPDU endpoints. Every model keeps the original decoded payload in
``raw`` so that any field not modelled explicitly remains accessible.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

class SwitchMode(str, Enum):
    """Target state accepted by the *switch outlet* endpoint."""
    ON = "on"
    OFF = "off"
    TOGGLE = "toggle"

class Status(str, Enum):
    """Status of a sensor, phase, fuse or outlet."""
    OK = "ok"
    WARNING = "warning"
    ALARM = "alarm"
    INACTIVE = "inactive"

    @classmethod
    def _missing_(cls, value: object) -> "Status | None":
        # Be lenient: unknown / unexpected status strings should not blow up.
        return None

@dataclass(slots=True)
class SmartPDUName:
    """A single entry of the *SmartPDU names* list."""

    id: int
    name: str
    type: int
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SmartPDUName":
        return cls(
            id=data["id"],
            name=data["name"],
            type=data["type"],
            raw=data,
        )


@dataclass(slots=True)
class SmartPDUSummary:
    """A SmartPDU as returned by the paginated *list* endpoint."""
    id: int
    name: str
    type: int
    is_active: bool
    address: str
    group_id: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SmartPDUSummary":
        return cls(
            id=data["id"],
            name=data["name"],
            type=data["type"],
            is_active=data.get("is_active", False),
            address=data.get("address", ""),
            group_id=data.get("group_id"),
            raw=data,
        )

@dataclass(slots=True)
class PageMeta:
    """Pagination metadata returned alongside list responses."""

    current_page: int | None = None
    from_: int | None = None
    last_page: int | None = None
    path: str | None = None
    per_page: int | None = None
    to: int | None = None
    total: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PageMeta":
        return cls(
            current_page=data.get("current_page"),
            from_=data.get("from"),
            last_page=data.get("last_page"),
            path=data.get("path"),
            per_page=data.get("per_page"),
            to=data.get("to"),
            total=data.get("total"),
            raw=data,
        )

@dataclass(slots=True)
class SmartPDUList:
    """The paginated result of the *SmartPDU list* endpoint."""
    data: list[SmartPDUSummary]
    links: dict[str, Any] = field(default_factory=dict)
    meta: PageMeta = field(default_factory=PageMeta)
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    def __iter__(self):
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SmartPDUList":
        return cls(
            data=[SmartPDUSummary.from_dict(item) for item in data.get("data", [])],
            links=data.get("links", {}),
            meta=PageMeta.from_dict(data.get("meta", {})),
            raw=data,
        )


@dataclass(slots=True)
class SmartPDUDetail:
    """Detailed configuration of a SmartPDU.

    Only the stable top-level identification fields are surfaced as attributes;
    the rich, device-dependent configuration blocks (``synchronicity``,
    ``monitoring``, ``surge_protection`` …) remain available through ``raw``.
    """
    id: int
    name: str
    type: int
    is_active: bool
    address: str
    group_id: int | None = None
    supplyline: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SmartPDUDetail":
        return cls(
            id=data["id"],
            name=data["name"],
            type=data["type"],
            is_active=data.get("is_active", False),
            address=data.get("address", ""),
            group_id=data.get("group_id"),
            supplyline=data.get("supplyline"),
            raw=data,
        )

@dataclass(slots=True)
class Outlet:
    """An outlet as returned by the *outlet overview* (``GET /outlets/{id}``)."""
    id: int
    name: str
    switch_dual: bool | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Outlet":
        return cls(
            id=data["id"],
            name=data["name"],
            switch_dual=data.get("switch_dual"),
            raw=data,
        )


@dataclass(slots=True)
class Sensor:
    """A generic measured value (voltage, current, power, …)."""
    assignment: str | None = None
    value: str | None = None
    status: Status | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "Sensor | None":
        if data is None:
            return None
        return cls(
            assignment=data.get("assignment"),
            value=data.get("value"),
            status=Status(data["status"]) if data.get("status") else None,
            raw=data,
        )

@dataclass(slots=True)
class OverviewOutlet:
    """An outlet entry inside the SmartPDU overview response."""
    id: int
    name: str
    status: Status | None
    is_switchable: bool
    is_on: bool
    pdu_subgroup_id: int | None = None
    outletblock_id: int | None = None
    switch_dual: bool | None = None
    layout: dict[str, Any] = field(default_factory=dict)
    switchingstate: Sensor | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OverviewOutlet":
        return cls(
            id=data["id"],
            name=data.get("name", ""),
            status=Status(data["status"]) if data.get("status") else None,
            is_switchable=data.get("is_switchable", False),
            is_on=data.get("is_on", False),
            pdu_subgroup_id=data.get("pdu_subgroup_id"),
            outletblock_id=data.get("outletblock_id"),
            switch_dual=data.get("switch_dual"),
            layout=data.get("layout", {}),
            switchingstate=Sensor.from_dict(data.get("switchingstate")),
            raw=data,
        )

@dataclass(slots=True)
class Phase:
    """An electrical phase inside the SmartPDU overview response."""

    id: int
    number: int | None
    name: str
    status: Status | None
    sensors: dict[str, Sensor] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    _SENSOR_KEYS = (
        "voltage",
        "current",
        "frequency",
        "activepower",
        "apparentpower",
        "reactivepower",
        "powerfactor",
        "consumption",
        "fuse",
    )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Phase":
        sensors: dict[str, Sensor] = {}
        for key in cls._SENSOR_KEYS:
            sensor = Sensor.from_dict(data.get(key))
            if sensor is not None:
                sensors[key] = sensor
        return cls(
            id=data["id"],
            number=data.get("number"),
            name=data.get("name", ""),
            status=Status(data["status"]) if data.get("status") else None,
            sensors=sensors,
            raw=data,
        )

@dataclass(slots=True)
class SmartPDUOverview:
    """The result of the *SmartPDU overview* endpoint."""

    width: int | None
    height: int | None
    pdu_subgroups: list[dict[str, Any]]
    phases: list[Phase]
    fuses: list[dict[str, Any]]
    outletblocks: list[dict[str, Any]]
    outlets: list[OverviewOutlet]
    units: dict[str, Any]
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SmartPDUOverview":
        return cls(
            width=data.get("width"),
            height=data.get("height"),
            pdu_subgroups=data.get("pdu_subgroups", []),
            phases=[Phase.from_dict(p) for p in data.get("phases", [])],
            fuses=data.get("fuses", []),
            outletblocks=data.get("outletblocks", []),
            outlets=[OverviewOutlet.from_dict(o) for o in data.get("outlets", [])],
            units=data.get("units", {}),
            raw=data,
        )
