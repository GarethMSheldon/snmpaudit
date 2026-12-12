# Legacy scaffold (kept for reference, not imported)

These files were already in the working directory when the repo was assembled,
from an earlier unfinished layout:

- `snmp_client.py`: a real pysnmp client (GET/GETNEXT, v1/v2c/v3).
- `dummy.py`: a simulated SNMP agent that answers from a JSON device profile.
- `clients.py`: picks the dummy or real backend.
- `model.py`: dataclasses for interfaces, MAC entries, ARP entries, sensors.
- `ci.yml.old`: the earlier CI workflow (it called `python -m snmpaudit dummy`, which the current CLI does not provide).

The live package is `src/snmpaudit/`. Anything here can be ported in or deleted.
