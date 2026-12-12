#!/usr/bin/env python3
"""Generate deterministic dummy audit reports. No real devices or live addresses.

Addresses use documentation ranges (RFC 5737), MACs use locally administered
prefixes, hostnames use example.* domains. Run from the repo root:

    python scripts/make_dummy_data.py

Writes examples/dummy/audits/*.json and examples/dummy/devices.csv.
"""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "examples" / "dummy"
SCHEMA = "snmpaudit/1"
AUDITED = "2026-12-12T09:00:00"
rng = random.Random(42)  # fixed seed: identical output every run

ENDPOINTS = [  # (hostname, interface alias) for access ports
    ("pc-finance-03.corp.example", "desk-2F-14"),
    ("printer-2f.corp.example", "printer 2F hall"),
    ("esxi-01.lab.example", "esxi-01 vmnic0"),
    ("cam-lobby.sec.example", "CCTV lobby"),
    ("pc-hr-11.corp.example", "desk-3F-02"),
    ("srv-db-02.prod.example", "srv-db-02 eth0"),
    ("laptop-dev-07.corp.example", ""),
    ("voip-phone-44.voice.example", "IP phone 44"),
    ("pc-ops-05.corp.example", "NOC-desk-5"),
    ("srv-backup-01.prod.example", "backup nic1"),
    ("ups-mgmt-card.mgmt.example", "mgmt"),
    ("pc-sales-09.corp.example", "desk-1F-09"),
    ("kiosk-reception.corp.example", "reception"),
    ("pc-eng-21.corp.example", "desk-4F-21"),
]

DEVICES = [
    {"host": "192.0.2.10", "name": "sw-core-01", "vendor": "Cisco", "model": "C9300-48P",
     "role": "core", "location": "DC1 Row-A Rack-01", "pen": 9, "oid": "1.3.6.1.4.1.9.1.2066",
     "descr": "Cisco IOS XE 17.9.4, C9300-48P", "ports": 50, "prefix": "Gi1/0/", "speed": 1000,
     "uplinks": {49: ("rtr-edge-01", "et-0/0/1"), 50: ("rtr-edge-01", "et-0/0/2")}},
    {"host": "192.0.2.11", "name": "sw-acc-02", "vendor": "Juniper", "model": "EX4300-48T",
     "role": "access", "location": "DC1 Row-B Rack-04", "pen": 2636,
     "oid": "1.3.6.1.4.1.2636.1.1.1.2.39", "descr": "Juniper Networks EX4300-48T, JUNOS 21.4R3",
     "ports": 48, "prefix": "ge-0/0/", "speed": 1000,
     "uplinks": {47: ("sw-core-01", "Gi1/0/11"), 48: ("sw-core-01", "Gi1/0/12")}},
    {"host": "198.51.100.1", "name": "rtr-edge-01", "vendor": "Juniper", "model": "MX204",
     "role": "router", "location": "DC1 Meet-Me Room", "pen": 2636,
     "oid": "1.3.6.1.4.1.2636.1.1.1.2.61", "descr": "Juniper Networks MX204, JUNOS 23.2R1",
     "ports": 8, "prefix": "et-0/0/", "speed": 100000,
     "uplinks": {1: ("sw-core-01", "Gi1/0/49"), 2: ("sw-core-01", "Gi1/0/50")}},
    {"host": "203.0.113.20", "name": "ups-dc1-a", "vendor": "APC/Schneider",
     "model": "Smart-UPS SRT 3000", "role": "ups", "location": "DC1 Electrical Room A",
     "pen": 318, "oid": "1.3.6.1.4.1.318.1.3.27.5", "descr": "APC Smart-UPS SRT 3000 AP9641",
     "ports": 0, "prefix": "", "speed": 0, "uplinks": {}},
    {"host": "203.0.113.99", "name": "dmz-fw-01", "vendor": "Fortinet", "model": "FortiGate 600F",
     "role": "firewall", "location": "DC1 DMZ rack", "pen": 12356, "oid": "", "descr": "",
     "ports": 0, "prefix": "", "speed": 0, "uplinks": {}, "offline": True},
]

SENSOR_SPECS = {  # role -> (name, unit, low, high, decimals)
    "core": [("Inlet temp", "°C", 22, 34, 1), ("Hotspot temp", "°C", 38, 62, 1),
             ("PSU1 power", "W", 120, 420, 0), ("PSU2 power", "W", 110, 400, 0),
             ("Fan tray 1", "RPM", 2800, 9200, 0)],
    "access": [("Inlet temp", "°C", 21, 31, 1), ("PSU1 power", "W", 90, 260, 0),
               ("Fan tray 1", "RPM", 2400, 7800, 0)],
    "router": [("CPU temp", "°C", 40, 71, 1), ("PSU1 power", "W", 300, 780, 0),
               ("Fan RPM", "RPM", 3000, 7800, 0)],
    "ups": [("Input voltage", "V AC", 226, 238, 1), ("Battery temp", "°C", 24, 31, 1),
            ("Load power", "W", 900, 2100, 0)],
}

MIB_ROOTS = {  # key -> (label, root OID)
    "system": ("SNMPv2-MIB (system)", "1.3.6.1.2.1.1"),
    "if": ("IF-MIB (interfaces)", "1.3.6.1.2.1.2"),
    "ip": ("IP-MIB (ARP, routes)", "1.3.6.1.2.1.4"),
    "bridge": ("BRIDGE-MIB (switching, FDB)", "1.3.6.1.2.1.17"),
    "entity": ("ENTITY-MIB (inventory)", "1.3.6.1.2.1.47"),
    "sensor": ("ENTITY-SENSOR-MIB (temp/power/fan)", "1.3.6.1.2.1.99"),
    "ups": ("UPS-MIB", "1.3.6.1.2.1.33"),
}
MIB_KEYS = {"core": ["system", "if", "bridge", "entity", "sensor"],
            "access": ["system", "if", "bridge", "entity", "sensor"],
            "router": ["system", "if", "ip", "entity", "sensor"],
            "ups": ["system", "ups"]}


def mac(*first):
    parts = list(first) + [f"{rng.randrange(256):02x}" for _ in range(6 - len(first))]
    return ":".join(parts)


def serial():
    return f"SN{rng.randrange(10**9, 10**10)}"


def system(d):
    return {"name": d["name"], "descr": d["descr"], "objid": d["oid"],
            "uptime": f"{rng.randrange(40, 900)} days, {rng.randrange(24)}:{rng.randrange(60):02d}:00.00",
            "location": d["location"], "contact": "netops@example.com"}


def inventory(d):
    rows = [{"index": "1", "name": f"{d['vendor']} chassis", "model": d["model"], "serial": serial()}]
    if d["role"] != "ups":
        rows.append({"index": "2", "name": "PSU 1", "model": "PWR-550-AC", "serial": serial()})
        rows.append({"index": "3", "name": "Fan tray 1", "model": "FAN-T1", "serial": serial()})
    return rows


def interfaces(d):
    rows = []
    for n in range(1, d["ports"] + 1):
        alias = f"uplink to {d['uplinks'][n][0]}" if n in d["uplinks"] else ""
        rows.append({"ifindex": n, "name": f"{d['prefix']}{n}", "descr": f"{d['prefix']}{n}",
                     "alias": alias, "oper": "up" if rng.random() > 0.12 else "down",
                     "speed_mbps": d["speed"], "mac": mac("02", "aa")})
    return rows


def mapping_for(d, ifaces):
    by_idx = {i["ifindex"]: i for i in ifaces}
    rows = []

    def add(ifindex, mac_, ip, hostname, bridge_port):
        i = by_idx.get(ifindex, {})
        nb = d["uplinks"].get(ifindex)
        rows.append({"mac": mac_, "ip": ip, "hostname": hostname, "bridge_port": bridge_port,
                     "ifindex": ifindex, "ifname": i.get("name"), "alias": i.get("alias"),
                     "oper": i.get("oper"), "speed_mbps": i.get("speed_mbps"),
                     "lldp_neighbor": nb[0] if nb else None,
                     "lldp_remote_port": nb[1] if nb else None})

    if d["role"] in ("core", "access"):
        free = [n for n in range(1, d["ports"] + 1) if n not in d["uplinks"]]
        rng.shuffle(free)
        # core switch serves a different set of hosts (10.30.x.x) than the access switch
        pool = ENDPOINTS[7:] + ENDPOINTS[:7] if d["role"] == "core" else ENDPOINTS
        base = "10.30" if d["role"] == "core" else "10.20"
        for k, port in enumerate(sorted(free[:len(pool)])):
            host, alias = pool[k]
            by_idx[port]["alias"] = alias
            by_idx[port]["oper"] = "up"
            add(port, mac("02", "10"), f"{base}.{rng.randrange(10, 15)}.{20 + k}", host, port)
        for port, (peer, _) in d["uplinks"].items():
            add(port, mac("02", "bb"), None, peer, port)
    elif d["role"] == "router":
        for port in d["uplinks"]:
            add(port, mac("02", "cc"), f"198.51.100.{port + 1}", None, None)
    rows.sort(key=lambda r: (r["ifindex"], r["mac"]))
    for i in ifaces:  # keep the interface table in sync with the mapping
        i["alias"] = by_idx[i["ifindex"]]["alias"]
        i["oper"] = by_idx[i["ifindex"]]["oper"]
    return rows


def sensors_for(d):
    out = []
    for idx, (name, unit, lo, hi, dec) in enumerate(SENSOR_SPECS.get(d["role"], []), start=1):
        out.append({"index": str(100 + idx), "name": name, "unit": unit,
                    "reading": round(rng.uniform(lo, hi), dec)})
    return out


def mibs_for(d):
    out = []
    for key in MIB_KEYS.get(d["role"], []):
        label, root = MIB_ROOTS[key]
        value = d["descr"][:80] if key == "system" else "responding"
        out.append({"mib": label, "root": root, "sample": f"{root}.1.0", "value": value})
    if d["pen"]:
        out.append({"mib": "Vendor enterprise MIBs", "root": "1.3.6.1.4.1",
                    "sample": f"1.3.6.1.4.1.{d['pen']}.1.0", "value": "responding"})
    return out


def make_audit(d):
    if d.get("offline"):
        return {"schema": SCHEMA, "host": d["host"], "port": 161, "audited_at": AUDITED,
                "elapsed_s": 4.2, "best_version": None,
                "versions": {"v1": "no response: No SNMP response received before timeout",
                             "v2c": "no response: No SNMP response received before timeout",
                             "v3": "not tried"},
                "error": "No SNMP response on v1/v2c/v3. Check IP, port, community, ACLs and firewalls.",
                "system": {}, "vendor": "", "inventory": [], "interfaces": [], "mapping": [],
                "sensors": [], "mibs": []}
    ifaces = interfaces(d)
    mapping = mapping_for(d, ifaces)
    versions = {"v1": "OK", "v2c": "OK", "v3": "not tried"}
    if d["role"] == "ups":
        versions["v1"] = "no response: No SNMP response received before timeout"
    return {"schema": SCHEMA, "host": d["host"], "port": 161, "audited_at": AUDITED,
            "elapsed_s": round(rng.uniform(1.2, 5.8), 1), "best_version": "v2c",
            "versions": versions, "error": None, "system": system(d), "vendor": d["vendor"],
            "inventory": inventory(d), "interfaces": ifaces, "mapping": mapping,
            "sensors": sensors_for(d), "mibs": mibs_for(d)}


UNIT_CODE = {"°C": 8, "W": 6, "RPM": 10, "V AC": 3}  # entPhySensorType codes


def write_snmprec(d, rep, base):
    """Write an snmpsim data file that serves this device's audit data over SNMP."""
    lines = {}

    def put(oid, tag, value):
        lines[oid] = f"{oid}|{tag}|{value}"

    s = rep["system"]
    put("1.3.6.1.2.1.1.1.0", "4", s["descr"])
    put("1.3.6.1.2.1.1.2.0", "6", s["objid"])
    put("1.3.6.1.2.1.1.3.0", "67", 1234567)
    put("1.3.6.1.2.1.1.4.0", "4", s["contact"])
    put("1.3.6.1.2.1.1.5.0", "4", s["name"])
    put("1.3.6.1.2.1.1.6.0", "4", s["location"])
    put("1.3.6.1.2.1.2.1.0", "2", len(rep["interfaces"]))
    for i in rep["interfaces"]:
        x = i["ifindex"]
        put(f"1.3.6.1.2.1.2.2.1.2.{x}", "4", i["descr"])
        put(f"1.3.6.1.2.1.2.2.1.5.{x}", "66", min(i["speed_mbps"] * 1_000_000, 4294967295))
        put(f"1.3.6.1.2.1.2.2.1.8.{x}", "2", 1 if i["oper"] == "up" else 2)
        put(f"1.3.6.1.2.1.31.1.1.1.1.{x}", "4", i["name"])
        put(f"1.3.6.1.2.1.31.1.1.1.15.{x}", "66", i["speed_mbps"])
        if i["mac"]:
            put(f"1.3.6.1.2.1.2.2.1.6.{x}", "4x", i["mac"].replace(":", ""))
        if i["alias"]:
            put(f"1.3.6.1.2.1.31.1.1.1.18.{x}", "4", i["alias"])
    for r in rep["mapping"]:  # bridge FDB, base ports, ARP and LLDP
        if r["bridge_port"] is not None:
            dec = ".".join(str(int(x, 16)) for x in r["mac"].split(":"))
            put(f"1.3.6.1.2.1.17.4.3.1.2.{dec}", "2", r["bridge_port"])
            put(f"1.3.6.1.2.1.17.1.4.1.2.{r['bridge_port']}", "2", r["ifindex"])
        if r["ip"]:
            put(f"1.3.6.1.2.1.4.22.1.2.{r['ifindex']}.{r['ip']}", "4x", r["mac"].replace(":", ""))
    for port, (peer, rport) in d["uplinks"].items():
        put(f"1.0.8802.1.1.2.1.4.1.1.9.0.{port}.1", "4", peer)
        put(f"1.0.8802.1.1.2.1.4.1.1.7.0.{port}.1", "4", rport)
    for row in rep["inventory"]:
        put(f"1.3.6.1.2.1.47.1.1.1.1.7.{row['index']}", "4", row["name"])
        put(f"1.3.6.1.2.1.47.1.1.1.1.13.{row['index']}", "4", row["model"])
        put(f"1.3.6.1.2.1.47.1.1.1.1.11.{row['index']}", "4", row["serial"])
    for snr in rep["sensors"]:
        idx = snr["index"]
        dec = 1 if snr["unit"] in ("°C", "V AC") else 0
        put(f"1.3.6.1.2.1.99.1.1.1.1.{idx}", "2", UNIT_CODE[snr["unit"]])
        put(f"1.3.6.1.2.1.99.1.1.1.2.{idx}", "2", 9)
        put(f"1.3.6.1.2.1.99.1.1.1.3.{idx}", "2", dec)
        put(f"1.3.6.1.2.1.99.1.1.1.4.{idx}", "2", round(snr["reading"] * 10 ** dec))
        put(f"1.3.6.1.2.1.47.1.1.1.1.7.{idx}", "4", snr["name"])
    if d["pen"]:
        put(f"1.3.6.1.4.1.{d['pen']}.1.0", "4", "vendor MIB present")

    base.mkdir(parents=True, exist_ok=True)
    body = "\n".join(lines[k] for k in sorted(lines, key=_idx_key)) + "\n"
    (base / "public.snmprec").write_text(body, encoding="utf-8")


def _idx_key(oid):
    return [int(x) for x in oid.split(".")]


def main():
    adir = OUT / "audits"
    adir.mkdir(parents=True, exist_ok=True)
    for old in adir.glob("*.json"):
        old.unlink()
    sim = OUT / "snmpsim"
    for old in sim.glob("*/public.snmprec"):
        old.unlink()
    for d in DEVICES:
        report = make_audit(d)
        (adir / f"{d['name']}.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if not d.get("offline"):
            write_snmprec(d, report, sim / d["name"])
    with open(OUT / "devices.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["host", "name", "vendor", "model", "role", "location", "snmp_community_env"])
        for d in DEVICES:
            w.writerow([d["host"], d["name"], d["vendor"], d["model"], d["role"],
                        d["location"], "SNMP_COMMUNITY_DC1"])
    print(f"wrote {len(DEVICES)} audits to {adir} and SNMP simulator data to {sim}")


if __name__ == "__main__":
    main()
