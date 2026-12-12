# Usage

## Command overview

```
snmpaudit audit HOST [options]          audit one device, write reports
snmpaudit lookup QUERY REPORT [...]     find an endpoint by IP, MAC, hostname or port
snmpaudit demo [options]                export the bundled dummy audits (no network)
snmpaudit tui                           open the terminal UI
snmpaudit --version
```

Run `python -m snmpaudit <command> -h` for full help. The installed console script `snmpaudit` takes the same arguments.

## audit

```
snmpaudit audit 192.0.2.11 -c public -o reports -f json,csv,md,html,pdf -v
```

| Option | Default | Meaning |
|---|---|---|
| `HOST` | required | IPv4 address or name |
| `-p, --port` | 161 | UDP port |
| `-c, --community` | `$SNMP_COMMUNITY` or `public` | v1/v2c community |
| `--v3-user` | none | SNMPv3 USM user; enables the v3 probe |
| `--v3-auth` | `$SNMP_V3_AUTH` | auth key (SHA is used when set) |
| `--v3-priv` | `$SNMP_V3_PRIV` | privacy key (AES-128 is used when set) |
| `-t, --timeout` | 2 | seconds per request |
| `-r, --retries` | 1 | retries per request |
| `--resolve-names` | off | reverse-DNS every mapped IP into a hostname |
| `-f, --formats` | all | comma list of `json,csv,md,html,pdf` |
| `-o, --out` | `reports` | output directory |
| `-v, --verbose` | off | print each collection step to stderr |

Exit status: `0` on success, `1` if no SNMP version answered, `2` if a requested format is unavailable (for example PDF without `reportlab`), `130` on Ctrl-C.

Secrets: prefer environment variables over typing keys into the shell, so they stay out of history:

```bash
export SNMP_COMMUNITY='...'
export SNMP_V3_AUTH='...' SNMP_V3_PRIV='...'
snmpaudit audit 192.0.2.11 --v3-user netops
```

Probing order is v1, then v2c, then v3 when a user is given. Every version that answers is recorded; the highest one that answers is used for collection.

## lookup

```
snmpaudit lookup QUERY reports/*.json [--by auto|ip|mac|host|port|text] [--json]
```

| `--by` | Matches | Example |
|---|---|---|
| `auto` (default) | IP if it parses as one, MAC if it is one, otherwise any field | `lookup 10.20.11.21 ...` |
| `ip` | the IP column | `lookup 10.20.11.21 --by ip ...` |
| `mac` | MAC, any spelling (`00:1A:..`, `00-1a-..`, `001a.2b3c.4d5e`) | `lookup 001a.2b3c.4d5e ...` |
| `port` | interface name, alias, ifIndex or bridge port | `lookup ge-0/0/11 --by port ...` |
| `host` | hostname or LLDP neighbour name, substring | `lookup cam-lobby --by host ...` |
| `text` | any field, substring | `lookup "CCTV" ...` |

Real output from the bundled dummy data:

```
$ python -m snmpaudit lookup 10.20.11.21 examples/dummy/audits/*.json
192.0.2.11  ip=10.20.11.21  mac=02:10:50:7a:58:26  port=ge-0/0/11  alias=printer 2F hall  name=printer-2f.corp.example

$ python -m snmpaudit lookup cam-lobby examples/dummy/audits/*.json
192.0.2.11  ip=10.20.13.23  mac=02:10:10:76:93:90  port=ge-0/0/14  alias=CCTV lobby  name=cam-lobby.sec.example
192.0.2.10  ip=10.30.10.30  mac=02:10:8e:b3:cc:a9  port=Gi1/0/42  alias=CCTV lobby  name=cam-lobby.sec.example
```

The second hit shows the same camera seen on the core switch's ARP and FDB. That is normal for any host that appears behind more than one switch in your topology.

Lookups read saved JSON reports, so you can search a whole week of audits without touching the network. `--json` prints the matches as a JSON array, with the host added to each row.

## demo

```
snmpaudit demo                       # writes examples/sample_output/
snmpaudit demo --data path/to/dir -o /tmp/out -f md,pdf
```

Reads `audits/*.json` from the data directory (default `examples/dummy`) and exports every format. Use it to check your install or to preview the output before a real audit.

## tui

```
snmpaudit tui
```

Fill in host, port and community, then press `Ctrl+R` (or Enter in the host field, or click Audit). Results fill five tabs:

| Tab | Shows |
|---|---|
| Overview | summary, system group, SNMP version results |
| Mapping | one row per learned MAC: IP, hostname, port, alias, state, speed, LLDP neighbour |
| Interfaces | every ifIndex with name, alias, oper state, Mbps, MAC |
| Sensors | ENTITY-SENSOR readings with unit |
| Inventory | chassis, PSU, fan models and serials |

| Key | Action |
|---|---|
| `Ctrl+R` | audit the host in the form |
| `Ctrl+F` | jump to the Mapping tab and focus the find box |
| `Ctrl+E` | export the current report to `./reports/` in all formats |
| `Ctrl+Q` | quit |
| `Tab`, arrows | move between fields and rows |

The find box filters the mapping as you type. Plain text searches every column; an IP, MAC or port name also works.

The TUI reads the community from `$SNMP_COMMUNITY` when it starts, shown as masked input.

## Python API

```python
from snmpaudit.core import audit
from snmpaudit.exporters import export
from snmpaudit.lookup import find

rep = audit("192.0.2.11", community="public", resolve_names=True)
if not rep["error"]:
    export(rep, "reports", ["json", "md"])
    print(find(rep["mapping"], "ge-0/0/11", by="port"))
```

`audit()` blocks until done. Call it from a thread when you need concurrency; the TUI does this.
