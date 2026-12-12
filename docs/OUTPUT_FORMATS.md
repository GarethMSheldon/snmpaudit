# Output formats and report schema

All formats are views of one report dict. The JSON file is the full, lossless version.

![Output formats](diagrams/output_formats.svg)

## Report schema `snmpaudit/1`

```json
{
  "schema": "snmpaudit/1",
  "host": "192.0.2.11",
  "port": 161,
  "audited_at": "2026-12-12T09:00:00",
  "elapsed_s": 2.4,
  "best_version": "v2c",
  "versions": {"v1": "OK", "v2c": "OK", "v3": "not tried"},
  "error": null,
  "system": {"name": "sw-acc-02", "descr": "...", "objid": "1.3.6.1.4.1.2636.1.1.1.2.39",
             "uptime": "...", "location": "...", "contact": "netops@example.com"},
  "vendor": "Juniper",
  "inventory": [{"index": "1", "name": "...", "model": "...", "serial": "..."}],
  "interfaces": [{"ifindex": 8, "name": "ge-0/0/8", "descr": "...", "alias": "desk-2F-14",
                  "oper": "up", "speed_mbps": 1000, "mac": "02:aa:..."}],
  "mapping": [{"mac": "02:10:32:6a:6c:87", "ip": "10.20.10.20",
               "hostname": "pc-finance-03.corp.example", "bridge_port": 8, "ifindex": 8,
               "ifname": "ge-0/0/8", "alias": "desk-2F-14", "oper": "up", "speed_mbps": 1000,
               "lldp_neighbor": null, "lldp_remote_port": null}],
  "sensors": [{"index": "101", "name": "Inlet temp", "unit": "°C", "reading": 22.9}],
  "mibs": [{"mib": "IF-MIB (interfaces)", "root": "1.3.6.1.2.1.2",
            "sample": "1.3.6.1.2.1.2.1.0", "value": "48"}]
}
```

## Field reference

| Section | Field | Type | Notes |
|---|---|---|---|
| top | `host`, `port` | str, int | as audited |
| top | `audited_at` | ISO 8601 local time | start of the audit |
| top | `elapsed_s` | float | wall-clock seconds |
| top | `best_version` | `v1` / `v2c` / `v3` / null | highest version that answered |
| top | `versions` | map | `OK`, `no data`, `no response: <reason>`, or `not tried` |
| top | `error` | str or null | set when no version answered or collection stopped |
| `system` | `name`, `descr`, `location`, `contact`, `objid`, `uptime` | str | empty when the OID is not implemented |
| `vendor` | str | from the sysObjectID enterprise number; `Enterprise N` if unknown |
| `inventory[]` | `index`, `name`, `model`, `serial` | str | only rows with a model or serial |
| `interfaces[]` | `ifindex`, `name`, `descr`, `alias`, `oper`, `speed_mbps`, `mac` | int, str, str or null | `oper` is up, down, testing, dormant, notPresent, lowerLayerDown or unknown |
| `mapping[]` | `mac`, `ip`, `hostname` | str or null | `ip` from ARP, `hostname` only with reverse DNS |
| `mapping[]` | `bridge_port`, `ifindex`, `ifname`, `alias`, `oper`, `speed_mbps` | int, str | from the join described in MAPPING.md |
| `mapping[]` | `lldp_neighbor`, `lldp_remote_port` | str or null | neighbour on that ifIndex |
| `sensors[]` | `index`, `name`, `unit`, `reading` | str, float | reading already scaled by precision and scale |
| `mibs[]` | `mib`, `root`, `sample`, `value` | str | one row per MIB root that answered |

## CSV

`<stem>_mapping.csv`, `<stem>_interfaces.csv`, `<stem>_sensors.csv`, `<stem>_inventory.csv`. Each has a header row and a `host` column, so you can concatenate files from many devices.

| File | Columns |
|---|---|
| `_mapping.csv` | host, mac, ip, hostname, bridge_port, ifindex, ifname, alias, oper, speed_mbps, lldp_neighbor, lldp_remote_port |
| `_interfaces.csv` | host, ifindex, name, descr, alias, oper, speed_mbps, mac |
| `_sensors.csv` | host, index, name, unit, reading |
| `_inventory.csv` | host, index, name, model, serial |

Combine a week of audits into one sheet:

```bash
awk 'FNR==1 && NR!=1 {next} 1' reports/*_mapping.csv > all_mapping.csv
```

## Markdown

A title, a bullet summary, an error quote when present, then one `##` section per table (System, SNMP versions, Inventory, Interfaces, Port / MAC / IP mapping, Sensor readings, MIB roots responding). Empty sections read `_none_`. Pipes in cell values are escaped.

## HTML

A single self-contained page with inline CSS and no external assets. The same sections as Markdown, as HTML tables. Safe to attach to email.

## PDF

Landscape A4, one header block, then the same sections as tables with wrapped cells. Requires `reportlab` (`pip install "snmpaudit[pdf]"`); without it the CLI exits with status 2 and a message.

## File naming

`<host>_<audited_at>` with any character outside `A-Za-z0-9._-` replaced by `_`. Example: `192.0.2.11_2026-12-12T09_00_00.json`. Re-running an audit in the same second overwrites the files.
