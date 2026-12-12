"""Real SNMP backend built on pysnmp (lextudio fork). Read-only: GET and GETNEXT only."""
from __future__ import annotations

from pysnmp.hlapi import (
    CommunityData, ContextData, ObjectIdentity, ObjectType, SnmpEngine,
    UdpTransportTarget, UsmUserData, getCmd, nextCmd,
    usmAesCfb128Protocol, usmHMACSHAAuthProtocol, usmNoAuthProtocol, usmNoPrivProtocol,
)
from pysnmp.proto.rfc1902 import (
    Counter32, Counter64, Gauge32, Integer, Integer32, OctetString, TimeTicks, Unsigned32,
)

_MISSING = {"NoSuchObject", "NoSuchInstance", "EndOfMibView"}


def _py(value):
    """Convert a pysnmp value into a plain Python value (int, bytes or str)."""
    if value.__class__.__name__ in _MISSING:
        return None
    if isinstance(value, OctetString):
        return value.asOctets()
    if isinstance(value, (Integer, Integer32, Counter32, Counter64, Gauge32, Unsigned32, TimeTicks)):
        return int(value)
    return value.prettyPrint()


class RealSnmpClient:
    def __init__(self, host, port=161, version="v2c", community="public",
                 user="", auth_key="", priv_key="", timeout=2, retries=1):
        self.engine = SnmpEngine()
        self.target = UdpTransportTarget((host, port), timeout=timeout, retries=retries)
        self.version = version
        if version == "v3":
            self.auth = UsmUserData(
                user,
                authKey=auth_key or None,
                privKey=priv_key or None,
                authProtocol=usmHMACSHAAuthProtocol if auth_key else usmNoAuthProtocol,
                privProtocol=usmAesCfb128Protocol if priv_key else usmNoPrivProtocol,
            )
        else:
            self.auth = CommunityData(community, mpModel=0 if version == "v1" else 1)

    def get(self, oids):
        err, status, _, binds = next(getCmd(
            self.engine, self.auth, self.target, ContextData(),
            *[ObjectType(ObjectIdentity(o)) for o in oids]))
        if err or status:
            return {}
        return {str(oid): _py(val) for oid, val in binds}

    def walk(self, base, limit=2000):
        rows, prefix = [], base + "."
        for err, status, _, binds in nextCmd(
                self.engine, self.auth, self.target, ContextData(),
                ObjectType(ObjectIdentity(base)), lexicographicMode=False):
            if err or status:
                break
            stop = False
            for oid, val in binds:
                s = str(oid)
                if not s.startswith(prefix):
                    stop = True
                    break
                rows.append((s, _py(val)))
                if len(rows) >= limit:
                    stop = True
                    break
            if stop:
                break
        return rows
