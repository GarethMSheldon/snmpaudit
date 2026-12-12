"""Plain data classes produced by the audit and consumed by mapping and reports."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Interface:
    index: int
    descr: str
    alias: str = ""
    speed_mbps: int | None = None
    mac: str = ""
    admin: str = "?"
    oper: str = "?"


@dataclass
class MacEntry:
    """One learned MAC address from the bridge forwarding database."""
    mac: str
    bridge_port: int
    ifindex: int | None
    ifname: str = ""


@dataclass
class ArpEntry:
    ip: str
    mac: str
    ifindex: int
    ifname: str = ""
    hostname: str = ""


@dataclass
class Sensor:
    name: str
    kind: str
    unit: str
    reading: float
    status: str = "ok"


@dataclass
class Device:
    host: str
    port: int = 161
    audited_at: str = ""
    elapsed_s: float = 0.0
    best_version: str = ""
    versions: dict[str, str] = field(default_factory=dict)
    system: dict[str, str] = field(default_factory=dict)
    vendor: str = ""
    hostname: str = ""
    if_total: int = 0
    interfaces: list[Interface] = field(default_factory=list)
    mibs: list[dict[str, str]] = field(default_factory=list)
    sensors: list[Sensor] = field(default_factory=list)
    inventory: list[dict[str, Any]] = field(default_factory=list)
    mac_table: list[MacEntry] = field(default_factory=list)
    arp: list[ArpEntry] = field(default_factory=list)
    error: str | None = None

    @property
    def ports_up(self) -> int:
        return sum(1 for i in self.interfaces if i.oper == "up")

    @property
    def ports_down(self) -> int:
        """Interfaces that are not up (down, testing, dormant, unknown...)."""
        return sum(1 for i in self.interfaces if i.oper != "up")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
