"""SNMP audit engine. Read-only: only GET and GETNEXT are ever sent.

Built on the pysnmp asyncio high-level API (pysnmp-lextudio 6.x). The public
audit() is synchronous; it runs the async collector with asyncio.run().
"""
import asyncio
import socket
import time
from datetime import datetime

from pysnmp.hlapi.asyncio import (
    SnmpEngine, CommunityData, UsmUserData, UdpTransportTarget, ContextData,
    ObjectType, ObjectIdentity, getCmd, nextCmd,
    usmHMACSHAAuthProtocol, usmAesCfb128Protocol, usmNoAuthProtocol, usmNoPrivProtocol,
)
from pysnmp.proto.rfc1905 import NoSuchObject, NoSuchInstance, EndOfMibView

from . import SCHEMA, oids
from .util import mac_from_bytes, mac_from_oid_suffix, scaled


class SnmpError(Exception):
    """The request could not be sent, timed out, or the agent rejected it."""


def _valid(v):
    return v is not None and not isinstance(v, (NoSuchObject, NoSuchInstance, EndOfMibView))


def _txt(v):
    return v.prettyPrint() if _valid(v) else ""


def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _mac(v):
    try:
        return mac_from_bytes(bytes(v.asOctets()))
    except Exception:
        return None


def _idx_key(s):
    return [int(x) if x.isdigit() else 0 for x in str(s).split(".")]


def _flat(binds):
    """pysnmp returns varBinds flat for GET but nested for GETNEXT; flatten both."""
    for item in binds:
        if isinstance(item, (list, tuple)):
            yield from _flat(item)
        else:
            yield item


def _pair(vb):
    """Return (oid, value) from one varBind. pysnmp ObjectType iterates as (name, value)."""
    if isinstance(vb, tuple):
        return vb[0], vb[1]
    name, val = list(vb)
    return name, val


def build_auth(version, community="public", v3=None):
    """v1/v2c use a community string. v3 uses a USM user with optional auth and priv keys."""
    if version == "v3":
        v3 = v3 or {}
        return UsmUserData(
            v3["user"],
            authKey=v3.get("auth_key") or None,
            privKey=v3.get("priv_key") or None,
            authProtocol=usmHMACSHAAuthProtocol if v3.get("auth_key") else usmNoAuthProtocol,
            privProtocol=usmAesCfb128Protocol if v3.get("priv_key") else usmNoPrivProtocol,
        )
    return CommunityData(community, mpModel=0 if version == "v1" else 1)


class Session:
    """One SNMP agent with one auth. Shares a single engine for all requests."""

    def __init__(self, host, port, auth, timeout=2, retries=1):
        self.auth = auth
        self.engine = SnmpEngine()
        self.target = UdpTransportTarget((host, port), timeout=timeout, retries=retries)

    async def get(self, oid):
        err, status, _, binds = await getCmd(
            self.engine, self.auth, self.target, ContextData(), ObjectType(ObjectIdentity(oid)))
        if err or status:
            raise SnmpError(str(err or status.prettyPrint()))
        for vb in _flat(binds):
            _, val = _pair(vb)
            return val if _valid(val) else None
        return None

    async def walk(self, base, limit=2000):
        """Walk a subtree with repeated GETNEXT. Returns {index_suffix: raw_value}."""
        out, prefix, cur = {}, base + ".", base
        while len(out) < limit:
            err, status, _, binds = await nextCmd(
                self.engine, self.auth, self.target, ContextData(), ObjectType(ObjectIdentity(cur)))
            if err or status or not binds:
                break
            oid, val = _pair(next(_flat(binds)))
            oid = str(oid)
            if not oid.startswith(prefix) or not _valid(val):
                break
            out[oid[len(prefix):]] = val
            cur = oid
        return out


async def _try_get(sess, oid):
    try:
        return await sess.get(oid)
    except SnmpError:
        return None


def _rdns(ip):
    try:
        return socket.gethostbyaddr(ip)[0]
    except OSError:
        return None


async def _lldp(sess):
    """Local port number -> {name, port} of the LLDP neighbour on that port."""
    names = await sess.walk(oids.T["lldpRemSysName"], 1000)
    ports = await sess.walk(oids.T["lldpRemPortId"], 1000)
    out = {}
    for suffix, v in names.items():
        parts = suffix.split(".")
        if len(parts) >= 2 and parts[1].isdigit():
            out[int(parts[1])] = {"name": _txt(v), "port": _txt(ports.get(suffix))}
    return out


def _row(mac, bport, ifindex, ifaces, arp_ip, lldp, resolve_names):
    ip = arp_ip.get(mac)
    iface = ifaces.get(str(ifindex), {})
    nb = lldp.get(ifindex, {})
    return {
        "mac": mac, "ip": ip,
        "hostname": _rdns(ip) if (resolve_names and ip) else None,
        "bridge_port": bport, "ifindex": ifindex,
        "ifname": iface.get("name"), "alias": iface.get("alias"),
        "oper": iface.get("oper"), "speed_mbps": iface.get("speed_mbps"),
        "lldp_neighbor": nb.get("name"), "lldp_remote_port": nb.get("port"),
    }


def audit(host, port=161, community="public", v3=None, timeout=2, retries=1,
          resolve_names=False, log=None):
    """Run a full read-only audit of one device and return a report dict."""
    return asyncio.run(_audit(host, port, community, v3, timeout, retries, resolve_names, log))


async def _audit(host, port, community, v3, timeout, retries, resolve_names, log):
    log = log or (lambda msg: None)
    t0 = time.time()
    report = {
        "schema": SCHEMA, "host": host, "port": port,
        "audited_at": datetime.now().isoformat(timespec="seconds"),
        "elapsed_s": None, "best_version": None, "error": None,
        "versions": {"v1": "not tried", "v2c": "not tried", "v3": "not tried"},
        "system": {}, "vendor": "", "inventory": [], "interfaces": [],
        "mapping": [], "sensors": [], "mibs": [],
    }

    session = None
    candidates = [("v1", build_auth("v1", community)), ("v2c", build_auth("v2c", community))]
    if v3 and v3.get("user"):
        candidates.append(("v3", build_auth("v3", v3=v3)))
    for name, auth in candidates:  # later (higher) versions win when several answer
        log(f"probing SNMP {name}")
        sess = Session(host, port, auth, timeout, retries)
        try:
            ok = _valid(await sess.get(oids.SYS["descr"]))
            report["versions"][name] = "OK" if ok else "no data"
            if ok:
                session, report["best_version"] = sess, name
        except SnmpError as e:
            report["versions"][name] = f"no response: {e}"

    if session is None:
        report["error"] = "No SNMP response on v1/v2c/v3. Check IP, port, community, ACLs and firewalls."
    else:
        try:
            await _collect(session, report, resolve_names, log)
        except SnmpError as e:
            report["error"] = str(e)
    report["elapsed_s"] = round(time.time() - t0, 1)
    return report


async def _collect(sess, report, resolve_names, log):
    T = oids.T

    # 1. System group
    log("reading system group")
    for key in ("descr", "name", "location", "contact", "objid", "uptime"):
        v = await _try_get(sess, oids.SYS[key])
        # sysObjectID: prettyPrint() gives symbolic names (SNMPv2-SMI::enterprises...), str() the dotted OID
        report["system"][key] = str(v) if (key == "objid" and _valid(v)) else _txt(v)
    objid = report["system"]["objid"]
    p = objid.split(".")
    if objid.startswith("1.3.6.1.4.1.") and len(p) > 6 and p[6].isdigit():
        report["vendor"] = oids.PEN.get(int(p[6]), f"Enterprise {p[6]}")

    # 2. ENTITY-MIB inventory
    log("reading ENTITY-MIB inventory")
    ent_names = await sess.walk(T["entPhysicalName"], 300)
    models = await sess.walk(T["entPhysicalModelName"], 300)
    serials = await sess.walk(T["entPhysicalSerialNum"], 300)
    for idx in sorted(set(ent_names) | set(models) | set(serials), key=_idx_key):
        row = {"index": idx, "name": _txt(ent_names.get(idx)),
               "model": _txt(models.get(idx)), "serial": _txt(serials.get(idx))}
        if row["model"] or row["serial"]:
            report["inventory"].append(row)

    # 3. IF-MIB interfaces
    log("reading IF-MIB interfaces")
    names = await sess.walk(T["ifName"])
    descr = await sess.walk(T["ifDescr"])
    alias = await sess.walk(T["ifAlias"])
    oper = await sess.walk(T["ifOperStatus"])
    speed = await sess.walk(T["ifSpeed"])
    hispeed = await sess.walk(T["ifHighSpeed"])
    phys = await sess.walk(T["ifPhysAddress"])
    ifaces = {}
    for idx in sorted(set(names) | set(descr) | set(oper), key=_idx_key):
        hs = _int(hispeed.get(idx), 0)
        mbps = hs if hs else _int(speed.get(idx), 0) // 1_000_000
        ifaces[idx] = {
            "ifindex": int(idx),
            "name": _txt(names.get(idx)) or _txt(descr.get(idx)),
            "descr": _txt(descr.get(idx)),
            "alias": _txt(alias.get(idx)),
            "oper": oids.OPER_STATUS.get(_int(oper.get(idx), -1), "unknown"),
            "speed_mbps": mbps,
            "mac": _mac(phys[idx]) if idx in phys else None,
        }
    report["interfaces"] = list(ifaces.values())

    # 4. Mapping: FDB (MAC -> bridge port), base ports (bridge port -> ifIndex),
    #    ARP (MAC -> IP), LLDP (port -> neighbour). See docs/MAPPING.md.
    log("reading bridge FDB, ARP and LLDP")
    bport_if = {_int(k, 0): _int(v, 0)
                for k, v in (await sess.walk(T["dot1dBasePortIfIndex"])).items()}
    fdb = await sess.walk(T["dot1dTpFdbPort"], 5000)
    if not fdb:  # VLAN-aware bridges expose the FDB in Q-BRIDGE-MIB instead
        fdb = await sess.walk(T["dot1qTpFdbPort"], 5000)
    arp_ip, arp_ifindex = {}, {}
    for suffix, v in (await sess.walk(T["arpPhys"], 5000)).items():
        parts = suffix.split(".")
        mac = _mac(v)
        if mac and len(parts) >= 5:
            arp_ip[mac] = ".".join(parts[-4:])
            arp_ifindex[mac] = int(parts[0])
    lldp = await _lldp(sess)

    rows, seen = [], set()
    for suffix, v in fdb.items():
        mac = mac_from_oid_suffix(suffix)
        if not mac:
            continue
        bport = _int(v, 0)
        ifindex = bport_if.get(bport, bport)  # no base-port table -> assume identity
        rows.append(_row(mac, bport, ifindex, ifaces, arp_ip, lldp, resolve_names))
        seen.add(mac)
    for mac in arp_ip:  # ARP-only endpoints (routers, gateways, L3 neighbours)
        if mac not in seen:
            rows.append(_row(mac, None, arp_ifindex[mac], ifaces, arp_ip, lldp, resolve_names))
    report["mapping"] = sorted(rows, key=lambda r: (r["ifindex"] or 0, r["mac"]))

    # 5. ENTITY-SENSOR-MIB readings
    log("reading ENTITY-SENSOR-MIB")
    types = await sess.walk(T["entPhySensorType"], 500)
    if types:
        scale = await sess.walk(T["entPhySensorScale"], 500)
        prec = await sess.walk(T["entPhySensorPrecision"], 500)
        vals = await sess.walk(T["entPhySensorValue"], 500)
        for idx, t in sorted(types.items(), key=lambda kv: _idx_key(kv[0])):
            if idx not in vals:
                continue
            try:
                reading = scaled(vals[idx], _int(scale.get(idx), 9), _int(prec.get(idx), 0))
            except (TypeError, ValueError):
                continue
            report["sensors"].append({
                "index": idx,
                "name": _txt(ent_names.get(idx)) or f"sensor {idx}",
                "unit": oids.SENSOR_UNITS.get(_int(t, -1), "other"),
                "reading": round(reading, 2),
            })

    # 6. Which MIB roots answer
    log("probing MIB roots")
    for root, label in oids.MIB_ROOTS.items():
        first = await sess.walk(root, 1)
        if first:
            suffix, v = next(iter(first.items()))
            report["mibs"].append({"mib": label, "root": root,
                                   "sample": f"{root}.{suffix}", "value": _txt(v)[:80]})
