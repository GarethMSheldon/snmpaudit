"""Dummy SNMP backend: simulates devices described in data/dummy/devices.json.

It answers get() and walk() from an in-memory OID table, so the audit code path
is identical to a real network scan. Use it for demos, tests and training.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import oids as O

PROFILE_PATH = Path(__file__).resolve().parents[2] / "data" / "dummy" / "devices.json"


def _key(oid: str) -> tuple:
    return tuple(int(x) for x in oid.split("."))


def _mac_bytes(mac: str) -> bytes:
    return bytes(int(x, 16) for x in mac.split(":"))


def load_profiles(path=PROFILE_PATH) -> dict[str, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {d["host"]: d for d in data["devices"]}


def build_store(p: dict) -> dict[str, object]:
    s: dict[str, object] = {}
    for k, oid in O.SYS.items():
        s[oid] = p["system"][k]
    s[O.IF_NUMBER] = len(p["interfaces"])
    for i in p["interfaces"]:
        x = i["index"]
        s[f"{O.IF_DESCR}.{x}"] = i["descr"]
        s[f"{O.IF_SPEED}.{x}"] = i.get("speed_mbps", 0) * 1_000_000
        s[f"{O.IF_PHYS}.{x}"] = _mac_bytes(i["mac"]) if i.get("mac") else b""
        s[f"{O.IF_ADMIN}.{x}"] = i.get("admin", 1)
        s[f"{O.IF_OPER}.{x}"] = i.get("oper", 1)
        s[f"{O.IF_ALIAS}.{x}"] = i.get("alias", "")
    for b in p.get("bridge_ports", []):
        s[f"{O.BP_IFINDEX}.{b['port']}"] = b["ifindex"]
    for e in p.get("fdb", []):
        suffix = ".".join(str(b) for b in _mac_bytes(e["mac"]))
        s[f"{O.FDB_PORT}.{suffix}"] = e["port"]
    for a in p.get("arp", []):
        s[f"{O.ARP_MAC}.{a['ifindex']}.{a['ip']}"] = _mac_bytes(a["mac"])
    for n, sn in enumerate(p.get("sensors", []), start=1):
        s[f"{O.ESM_TYPE}.{n}"] = sn["type"]
        s[f"{O.ESM_SCALE}.{n}"] = sn.get("scale", 9)
        s[f"{O.ESM_PREC}.{n}"] = sn.get("precision", 0)
        s[f"{O.ESM_VALUE}.{n}"] = sn["value"]
        s[f"{O.ENT_NAME}.{n}"] = sn["name"]
        s[f"{O.ENT_CLASS}.{n}"] = 8  # sensor
    for n, it in enumerate(p.get("inventory", []), start=101):
        s[f"{O.ENT_NAME}.{n}"] = it["name"]
        s[f"{O.ENT_CLASS}.{n}"] = it["class"]
        s[f"{O.ENT_MODEL}.{n}"] = it.get("model", "")
        s[f"{O.ENT_SERIAL}.{n}"] = it.get("serial", "")
    return s


class DummyClient:
    """Same interface as RealSnmpClient: get(oids) and walk(base, limit)."""

    def __init__(self, profile: dict, version: str = "v2c"):
        self.profile = profile
        self.version = version
        self.supported = profile.get("snmp_versions", ["v1", "v2c"])
        self.store = build_store(profile)
        self.keys = sorted(self.store, key=_key)
        self.dns = profile.get("dns", {})

    def _answers(self) -> bool:
        return self.version in self.supported

    def get(self, oids):
        if not self._answers():
            return {}
        return {o: self.store[o] for o in oids if o in self.store}

    def walk(self, base, limit=2000):
        if not self._answers():
            return []
        prefix, rows = base + ".", []
        for k in self.keys:
            if k.startswith(prefix):
                rows.append((k, self.store[k]))
                if len(rows) >= limit:
                    break
        return rows

    def resolve(self, ip: str) -> str:
        """Simulated reverse DNS (taken from the profile's dns map)."""
        return self.dns.get(ip, "")
