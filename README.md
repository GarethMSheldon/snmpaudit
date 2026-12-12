# snmpaudit

A read-only SNMP audit tool for data-centre and network engineers. Point it at a switch, router, UPS or firewall and get, in one pass:

- **Device info:** sysName, sysDescr, sysObjectID (with vendor), uptime, location, contact.
- **Inventory:** chassis, PSU, fan and module models and serial numbers (ENTITY-MIB).
- **Interfaces:** name, alias, admin/oper state, speed, MAC (IF-MIB).
- **Port mapping:** which MAC, IP, hostname and LLDP neighbour sit behind each physical port (BRIDGE-MIB FDB, ARP, LLDP).
- **Readings:** temperature, power and fan sensors (ENTITY-SENSOR-MIB).
- **MIB coverage:** which MIB roots the device answers, so you know what else you can poll.
- **Output** as JSON, CSV, Markdown, HTML or PDF, plus a terminal UI with live search.

It never writes to a device. Only GET and GETNEXT are sent.

![Component architecture](docs/diagrams/architecture.svg)

## Quick start

```bash
git clone https://github.com/<you>/snmpaudit.git && cd snmpaudit
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[pdf]"            # pysnmp, textual, reportlab

python -m snmpaudit demo           # no network needed: exports the bundled dummy audits
python -m snmpaudit tui            # open the terminal UI
python -m snmpaudit audit 192.0.2.11 -c "$SNMP_COMMUNITY" -o reports
python -m snmpaudit lookup 10.20.11.21 reports/*.json
```

Demo output (from the bundled dummy data) is in [`examples/sample_output/`](examples/sample_output/).

## What you can ask it

| Question | Command |
|---|---|
| What is this box, who makes it, what serial is it? | `audit HOST` (system and inventory sections) |
| What is plugged into port ge-0/0/11? | `lookup ge-0/0/11 reports/*.json --by port` |
| Which port is this IP behind? | `lookup 10.20.11.21 reports/*.json` |
| Which port is this MAC on? | `lookup 02:10:50:7a:58:26 reports/*.json` |
| Where does host `cam-lobby` plug in? | `lookup cam-lobby reports/*.json --by host` |
| Are the PSUs and fans in range? | `audit HOST` then open the Sensors table or `*_sensors.csv` |
| What do I hand over to the change board? | `audit HOST -f pdf,md` |

## Outputs

![Output formats](docs/diagrams/output_formats.svg)

| Format | File(s) | Use |
|---|---|---|
| JSON | `host_time.json` | Full report, machine readable, input for `lookup` |
| CSV | `_mapping`, `_interfaces`, `_sensors`, `_inventory` `.csv` | Spreadsheets, databases, ticket imports |
| Markdown | `host_time.md` | Wiki pages, change tickets |
| HTML | `host_time.html` | One file to open in a browser |
| PDF | `host_time.pdf` | Landscape handover report (needs `reportlab`) |

Field-by-field details are in [docs/OUTPUT_FORMATS.md](docs/OUTPUT_FORMATS.md).

## Terminal UI

![TUI layout](docs/diagrams/tui_layout.svg)

Tabs: Overview, Mapping, Interfaces, Sensors, Inventory. Keys: `Ctrl+R` audit, `Ctrl+F` search the mapping, `Ctrl+E` export, `Ctrl+Q` quit. Full key list in [docs/USAGE.md](docs/USAGE.md#terminal-ui).

## Repository layout

```
snmpaudit/
├── src/snmpaudit/        the package
│   ├── core.py           async SNMP engine and audit() (read-only)
│   ├── oids.py           OID tables, PEN vendor map, MIB roots (extend here)
│   ├── util.py           MAC normalisation, ENTITY-SENSOR scaling
│   ├── lookup.py         find by IP, MAC, hostname, port
│   ├── exporters.py      JSON, CSV, Markdown, HTML, PDF renderers
│   ├── cli.py            command line: audit, lookup, demo, tui
│   └── tui.py            Textual terminal UI
├── tests/                pytest suite (23 tests, no network needed)
├── scripts/
│   ├── make_dummy_data.py   regenerates examples/dummy
│   └── run_simulators.sh    starts simulated SNMP agents for end-to-end tests
├── examples/
│   ├── dummy/            dummy audits, device list, SNMP simulator data
│   └── sample_output/    exports produced by `snmpaudit demo`
├── docs/                 documentation and SVG diagrams
├── legacy/scaffold/      earlier unfinished files, kept for reference
└── .github/workflows/ci.yml
```

## Documentation

| Document | Contents |
|---|---|
| [docs/USAGE.md](docs/USAGE.md) | Every command, option, environment variable and TUI key |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Modules, data flow, extension points, design decisions |
| [docs/MAPPING.md](docs/MAPPING.md) | How MAC, port, IP, hostname and LLDP are joined, with assumptions |
| [docs/OUTPUT_FORMATS.md](docs/OUTPUT_FORMATS.md) | Report schema and the column list of every export |
| [docs/OID_REFERENCE.md](docs/OID_REFERENCE.md) | Every OID the tool reads, with its MIB and index |
| [docs/SIMULATOR.md](docs/SIMULATOR.md) | Test against dummy devices over real SNMP |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common failures and fixes |
| [docs/SECURITY.md](docs/SECURITY.md) | Read-only design, credential handling, handling of the output |

## Development

```bash
pip install -e ".[dev]"
pytest -q                         # unit, export, lookup, TUI and engine tests
python scripts/make_dummy_data.py # regenerate dummy data (deterministic)
scripts/run_simulators.sh         # optional: live SNMP tests against dummy agents
```

CI runs the test suite on Python 3.10 and 3.12 and the demo export on every push.

## Limitations

- **Vendor sensor MIBs are not read yet.** The tool uses the standard ENTITY-SENSOR-MIB. Vendor tables (for example CISCO-ENVMON-MIB or JUNIPER-MIB operating tables) are a planned extension in `oids.py`.
- **Hostnames need `--resolve-names`** (or the TUI, which turns it on). Without it the hostname column is empty; the tool does not guess names.
- **Mapping depends on device support.** Devices without BRIDGE-MIB give no FDB rows. Some switches only expose Q-BRIDGE-MIB, which is used as a fallback. See [MAPPING.md](docs/MAPPING.md).
- **pysnmp is pinned to the 6.x line** (`pysnmp-lextudio>=6.0,<7`). The lextudio package is marked deprecated upstream and a migration is pending. The sync `pysnmp.hlapi` API that many older examples use is no longer available in this line, so the engine uses the asyncio API.
- **Single-host audits.** Fleet runs are a loop over a device list; see the roadmap in [ARCHITECTURE.md](docs/ARCHITECTURE.md#roadmap).

## Licence

MIT. See [LICENSE](LICENSE).
