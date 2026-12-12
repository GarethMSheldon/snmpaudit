# Port, MAC, IP and hostname mapping

Goal: for any endpoint, answer "which physical port is it on, what is its IP, and what is its name?"

![Mapping join](diagrams/mapping_join.svg)

## The sources

| Source | MIB and table | Gives | Key |
|---|---|---|---|
| Learned MACs | BRIDGE-MIB `dot1dTpFdbPort` (or Q-BRIDGE `dot1qTpFdbPort`) | MAC to bridge port | MAC (in the OID index) |
| Base ports | BRIDGE-MIB `dot1dBasePortIfIndex` | bridge port to ifIndex | bridge port |
| Interfaces | IF-MIB `ifTable`, `ifXTable` | name, alias, oper, speed, MAC | ifIndex |
| ARP | IP-MIB `ipNetToMediaPhysAddress` | MAC to IP | MAC (value), ifIndex.IP (index) |
| Neighbours | LLDP-MIB `lldpRemSysName`, `lldpRemPortId` | neighbour name and remote port | local port number |
| Names | reverse DNS (optional) | IP to hostname | IP |

## The join

1. Read every FDB entry: MAC and bridge port.
2. Translate the bridge port to an ifIndex with the base-port table. If that table is missing, assume bridge port equals ifIndex.
3. Attach the interface row for that ifIndex: name, alias, oper state, speed.
4. Attach the IP from the ARP table by MAC. If there is no ARP entry, the IP stays empty.
5. Attach the LLDP neighbour for that ifIndex, if one is present.
6. Attach the hostname by reverse DNS, only with `--resolve-names`.
7. Add ARP-only rows for MACs that have an IP but no FDB entry (routers, gateways, and hosts on routed ports).

Rows are sorted by ifIndex, then MAC.

## Reading the result

| What you see | What it means |
|---|---|
| Many MACs on one port | a trunk, an uplink, or a hypervisor host behind a port |
| A MAC on an uplink whose LLDP neighbour is another switch | the uplink; the real endpoints are on the access switch |
| IP empty | the endpoint has not been ARP-resolved on this device (common for L2-only switches) |
| Hostname empty | no `--resolve-names`, or no PTR record |
| Same MAC on two devices | the endpoint is behind both; the lower-layer switch is the one with the true port |

## Assumptions and their limits

- **LLDP local port = ifIndex.** LLDP numbers ports by `lldpLocPortNum`. Most vendors set it equal to ifIndex, but not all do. If your LLDP column looks shifted, check the vendor.
- **Bridge port = ifIndex** when the base-port table is missing. Some vendors number bridge ports differently; then the port names will be wrong and the base-port table must be read.
- **Only learned MACs appear.** The FDB only holds MACs the switch has seen recently. A quiet endpoint may age out. Audit at a busy time, or repeat the audit.
- **VLANs.** The Q-BRIDGE table is used only when the dot1d table is empty. Its index is VLAN plus MAC, so the same MAC on two VLANs shows up once per VLAN in the raw data. The current join keeps one row per walk entry and does not deduplicate across VLANs.
- **ARP needs a routing device.** A pure switch has no ARP table. Use the router's audit to get IPs for the switch's MACs.

## Checking the mapping

```bash
snmpaudit lookup 02:10:50:7a:58:26 reports/*.json --by mac   # MAC to port and IP
snmpaudit lookup printer-2f reports/*.json --by host         # name to port
```

For a spot check, compare against the device CLI: `show mac address-table` (Cisco), `show ethernet-switching table` (Juniper), and `show lldp neighbors`. The FDB and LLDP results should agree with them.
