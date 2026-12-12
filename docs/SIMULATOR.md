# Test against dummy devices over real SNMP

The unit tests check parsing and exports. To check the protocol path (probing, walking, the join, sensor scaling), run the audit against simulated SNMP agents built from the dummy data. The agents answer over UDP on 127.0.0.1, so no real device is involved.

## Setup (once)

```bash
python3 -m venv .sim
.sim/bin/pip install snmpsim cryptography
```

`snmpsim` is kept in its own venv because it pins an older pysnmp than the tool uses.

## Start the agents

```bash
scripts/run_simulators.sh
```

| Device | Address | Source data |
|---|---|---|
| rtr-edge-01 | 127.0.0.1:1161 | `examples/dummy/snmpsim/rtr-edge-01/public.snmprec` |
| sw-acc-02 | 127.0.0.1:1162 | `examples/dummy/snmpsim/sw-acc-02/public.snmprec` |
| sw-core-01 | 127.0.0.1:1163 | `examples/dummy/snmpsim/sw-core-01/public.snmprec` |
| ups-dc1-a | 127.0.0.1:1164 | `examples/dummy/snmpsim/ups-dc1-a/public.snmprec` |

The agents run as user `nobody` (snmpsim refuses to run as root). Stop them with Ctrl-C.

The community for all four is `public`. dmz-fw-01 has no agent, so it is the offline test case.

## Audit them

```bash
python -m snmpaudit audit 127.0.0.1 -p 1162 -c public -o /tmp/live -v
python -m snmpaudit audit 127.0.0.1 -p 1163 -c public -o /tmp/live
python -m snmpaudit audit 127.0.0.1 -p 1199 -c public -o /tmp/live   # no agent: exit 1
```

## Expected results

The live audit of sw-acc-02 should reproduce the dummy source report: the same 16 mapping rows (MAC, IP, port, alias, LLDP), 48 interfaces and 3 sensor readings. Hostnames are empty in the live run unless you add `--resolve-names`, because the simulator has no DNS. The dummy JSON has them filled in as if they had been resolved.

To check this yourself:

```bash
python - <<'PY'
import json
live = json.load(open("/tmp/live/127.0.0.1_<timestamp>.json"))   # use the file the audit printed
dummy = json.load(open("examples/dummy/audits/sw-acc-02.json"))
key = lambda rows: {r["mac"]: (r["ifname"], r["ip"], r["lldp_neighbor"]) for r in rows}
print("mapping matches:", key(live["mapping"]) == key(dummy["mapping"]))
PY
```

## Why this matters

The simulator returns the same OIDs a real agent would, so a bug in probing, walking, index parsing or sensor scaling shows up here first. Two real bugs were found this way while the project was being built: the pysnmp varBind shapes (GET and GETNEXT return them differently) and the `sysObjectID` symbolic-name rendering. Keep this check in your release routine.

## Adding a device

1. Add an entry to `DEVICES` in `scripts/make_dummy_data.py`.
2. Run `python scripts/make_dummy_data.py`.
3. Restart `scripts/run_simulators.sh`. The new device gets the next free port.
