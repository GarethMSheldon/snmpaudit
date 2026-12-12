# Troubleshooting

## "No SNMP response on v1/v2c/v3"

The device did not answer sysDescr with any version. Check in this order:

1. **Reachability:** `ping HOST` and `nc -zvu HOST 161` (UDP is not confirmed by nc, so treat this as a hint).
2. **Community:** the v1/v2c community must match exactly and be allowed for your source address. Many devices restrict read communities to a management ACL.
3. **ACL and firewall:** the management plane ACL, host firewall or a DC firewall rule may block UDP 161 from your jump host.
4. **Port:** some devices run SNMP on a non-standard port. Use `-p`.
5. **Verbose:** add `-v` to see which versions were probed.
6. **Timeouts:** slow or busy devices may need `-t 5 -r 2`.

## v3 probe fails but v2c works

Check the USM user, the auth protocol and the priv protocol. This tool uses SHA for auth and AES-128 for priv. If the device uses MD5 or DES, v3 will time out; set the user to match or use v2c. A wrong key shows as a timeout, not an authentication error.

## Mapping is empty

- The device may not expose BRIDGE-MIB. Check the `mibs` list in the report: if `BRIDGE-MIB (switching)` is missing, the device has no FDB to read.
- Some vendors restrict the bridge MIB to a specific view. Check the SNMP view or the ACL for that OID tree.
- Routers have ARP but no FDB, so only ARP-only rows appear.

## Mapping ports look shifted

The base-port table is missing or the vendor numbers bridge ports differently. Compare `bridge_port` and `ifindex` in the JSON with the device CLI. See [MAPPING.md](MAPPING.md#assumptions-and-their-limits).

## Hostnames are empty

Hostnames only come from reverse DNS, and only with `--resolve-names` (the TUI turns it on). Check the PTR record with `dig -x <ip>`.

## Sensors are missing

- The device may not implement ENTITY-SENSOR-MIB. Many Cisco and Juniper platforms expose sensors through vendor MIBs instead; see the roadmap in [ARCHITECTURE.md](ARCHITECTURE.md#roadmap).
- Sensors with no value (`noSuchInstance`) are skipped, not shown as zero.

## "PDF export needs reportlab"

Install the extra: `pip install "snmpaudit[pdf]"` or `pip install reportlab`. The CLI exits with status 2 until it is installed.

## "pysnmp-lextudio package is deprecated" warning

This is an upstream notice. The tool pins `pysnmp-lextudio>=6.0,<7` and works with it. Ignore the warning or silence it with `PYTHONWARNINGS=ignore::RuntimeWarning`. See the migration note in the README.

## ImportError from pysnmp.hlapi

Older examples use the synchronous `pysnmp.hlapi` (`getCmd` without `await`). The line this project pins provides the asyncio API instead. Reinstall with `pip install -e .` so the pinned version is used.

## TUI looks garbled

Use a terminal at least 100 columns wide. Textual needs UTF-8; set `LANG=C.UTF-8` if box characters show as question marks.

## Slow audits

Each walk is a series of GETNEXT requests, so large tables take time. A 48-port switch with a busy FDB typically takes a few seconds on a LAN. For a WAN device, raise `--timeout`. For fleets, limit concurrency to 20 to 50 devices.
