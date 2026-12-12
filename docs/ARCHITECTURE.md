# Architecture

![Component architecture](diagrams/architecture.svg)

## Layers

| Layer | Modules | Responsibility | Touches the network? |
|---|---|---|---|
| Entry points | `cli.py`, `tui.py`, `__main__.py` | parse input, show results | no |
| Engine | `core.py` | probe versions, walk MIB tables, build the report | yes (GET, GETNEXT only) |
| Reference | `oids.py`, `util.py` | OID constants, vendor map, MAC and sensor maths | no |
| Analysis | `lookup.py` | find endpoints in a report | no |
| Output | `exporters.py` | render one report into five formats | no |

The engine is the only module that talks to devices. Everything else works on the report dict, which is why lookups and exports work offline from saved JSON.

## The audit flow

![audit() flow](diagrams/audit_flow.svg)

1. **Probe.** A GET of `sysDescr` is sent with each configured auth (v1, v2c, then v3). Each result is recorded in `versions`. The last success wins as the protocol for collection.
2. **Collect.** System scalars, the ENTITY-MIB inventory, IF-MIB table columns, the bridge FDB, ARP and LLDP tables, ENTITY-SENSOR-MIB values and a one-row probe of each MIB root.
3. **Join.** Mapping rows are built by joining tables on MAC and ifIndex (see [MAPPING.md](MAPPING.md)).
4. **Return.** A plain dict (schema `snmpaudit/1`). Errors are returned in `error`, not raised, so the CLI, TUI and scripts all handle them the same way.

## Concurrency

`core.audit()` runs one asyncio event loop per call with `asyncio.run()`. Inside one device, requests are sequential, which keeps load on the agent low. For fleets, run audits in a thread pool with a cap of 20 to 50 concurrent devices, as the TUI worker does for one device.

## Design decisions

- **Read-only by construction.** The code has no SET path. Walks use GETNEXT, and the engine never writes.
- **One report shape for everything.** The JSON schema is the contract. CSV, Markdown, HTML and PDF are views of it. Adding a format means writing one function.
- **Errors as data.** A device that does not answer still gets a report, with `error` set. Fleet scripts can export the failures too.
- **Missing data is empty, not guessed.** A missing hostname, serial or speed stays empty. Dummy data is clearly labelled and uses example.* and RFC 5737 address ranges.
- **Standard MIBs first.** Vendor tables are an add-on, so one tool works across vendors.

## Extension points

| To add | Edit |
|---|---|
| A vendor name for a sysObjectID enterprise number | `oids.PEN` |
| A new MIB root to probe | `oids.MIB_ROOTS` |
| A new table column | `oids.T`, then read it in `core._collect` |
| A new sensor unit name | `oids.SENSOR_UNITS` |
| A new export format | `exporters.py`: add a `to_*` function and a branch in `export()` |
| A new lookup mode | `lookup.find()` and the `--by` choices in `cli.py` |

## Roadmap

- Vendor sensor and environment MIBs (Cisco CISCO-ENVMON, Juniper operating tables, APC UPS-MIB detail).
- Fleet mode: CSV device list in, one report per device out, with a summary index.
- Move the engine to the pysnmp 7 line once the sync and asyncio APIs there are confirmed stable.
- Optional LLDP-based topology export as Graphviz or SVG.

## Legacy files

`legacy/scaffold/` holds an earlier layout (simulated backend, dataclass model, real pysnmp client). It is not imported. See its README.
