# snmpaudit

A read-only SNMP audit tool for data-centre and network engineers. Point it at a switch, router, UPS or firewall and get, in one pass:

- **Device info:** sysName, sysDescr, sysObjectID (with vendor), uptime, location, contact.
- **Inventory:** chassis, PSU, fan and module models and serial numbers (ENTITY-MIB).
- **Interfaces:** name, alias, oper state, speed, MAC (IF-MIB).
- **Port mapping:** which MAC, IP, hostname and LLDP neighbour sit behind each physical port (BRIDGE-MIB FDB, ARP, LLDP).
- **Readings:** temperature, power and fan sensors (ENTITY-SENSOR-MIB).
- **MIB coverage:** which MIB roots the device answers, so you know what else you can poll.
- **Output** as JSON, CSV, Markdown, HTML or PDF, plus a terminal UI with live search.

It never writes to a device. Only GET and GETNEXT are sent.

![Component architecture](docs/diagrams/architecture.svg)

## Quick start

```bash
unzip snmpaudit-repo.zip && cd snmpaudit        # or: git clone <your-repo-url> && cd snmpaudit
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[pdf]"                         # pysnmp, textual, reportlab (PDF is optional)

snmpaudit demo                                  # no network needed: exports the bundled dummy audits
snmpaudit tui                                   # open the terminal UI
snmpaudit audit 192.0.2.11 -o reports           # audit a real device (community from $SNMP_COMMUNITY)
snmpaudit lookup 10.20.11.21 reports/*.json     # find what sits behind an IP
```

A venv is recommended. On Ubuntu and other recent distributions, system-wide `pip install` is blocked by PEP 668 ("externally managed environment").

Demo output from the bundled dummy data is in [`examples/sample_output/`](examples/sample_output/).

## How to use

### 1. Set up

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[pdf]"          # drop [pdf] if you do not need PDF export
snmpaudit --version
```

If you are not using the console script, `python -m snmpaudit <command>` works the same way.

### 2. Try it without any devices

```bash
snmpaudit demo
```

This exports the bundled dummy audits to `examples/sample_output/` in every format. Open the `.html` or `.pdf` to see what a real report looks like.

### 3. Use the terminal UI

```bash
export SNMP_COMMUNITY='your-read-community'
snmpaudit tui
```

- Type a host or IP and press `Ctrl+R` (or Enter).
- Tabs: **Overview**, **Mapping** (MAC, IP, hostname, port, LLDP neighbour), **Interfaces**, **Sensors**, **Inventory**.
- `Ctrl+F` jumps to the mapping search. It filters as you type, so `10.20.11` or `ge-0/0/11` both work.
- `Ctrl+E` writes JSON, CSV, Markdown, HTML and PDF to `./reports/`.
- `Ctrl+Q` quits.

### 4. Audit from the command line

```bash
snmpaudit audit 192.0.2.11 -v                        # all formats into ./reports, with progress
snmpaudit audit 192.0.2.11 -f md,pdf -o /tmp/out     # only some formats, custom folder
snmpaudit audit 198.51.100.1 --resolve-names         # reverse-DNS the IPs into hostnames
snmpaudit audit 10.1.1.5 --v3-user netops            # SNMPv3; keys come from env vars
```

Keep secrets in environment variables so they stay out of shell history: `SNMP_COMMUNITY`, `SNMP_V3_AUTH`, `SNMP_V3_PRIV`.

Exit codes: `0` success, `1` no SNMP response, `2` a requested format is unavailable (usually PDF without reportlab), `130` interrupted.

### 5. Find an endpoint

Lookups read saved JSON reports, so they work offline and across many audits:

```bash
snmpaudit lookup 10.20.11.21 reports/*.json          # by IP
snmpaudit lookup 02:10:50:7a:58:26 reports/*.json    # by MAC (any spelling)
snmpaudit lookup ge-0/0/11 reports/*.json --by port  # by port name
snmpaudit lookup cam-lobby reports/*.json --by host  # by hostname or LLDP neighbour
snmpaudit lookup printer reports/*.json --json       # machine-readable output
```

Real output from the dummy data:

```
192.0.2.11  ip=10.20.11.21  mac=02:10:50:7a:58:26  port=ge-0/0/11  alias=printer 2F hall  name=printer-2f.corp.example
```

### 6. Test over real SNMP without hardware

```bash
python3 -m venv .sim && .sim/bin/pip install snmpsim cryptography
scripts/run_simulators.sh          # starts four simulated agents on 127.0.0.1:1161-1164
# in a second terminal:
snmpaudit audit 127.0.0.1 -p 1162 -c public
```

Ctrl+C in the first terminal stops the agents. The port table is in [docs/SIMULATOR.md](docs/SIMULATOR.md).

### 7. Where to read more

- [docs/USAGE.md](docs/USAGE.md): every option and TUI key.
- [docs/MAPPING.md](docs/MAPPING.md): how ports, MACs and IPs are joined, and the assumptions behind them. Read this before trusting a port mapping on a new vendor.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md): no response, empty mapping, missing sensors.
- [docs/SECURITY.md](docs/SECURITY.md): handling credentials and the sensitive report data.

**Before using it on production gear:** test with a single read-only community from a management host, and check the output against the device's own `show mac address-table` or equivalent. The mapping is only as good as the device's SNMP support.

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
