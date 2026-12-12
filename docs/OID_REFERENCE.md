# OID reference

Every OID the tool reads, from `src/snmpaudit/oids.py`. The index column shows what the table is keyed by. The value column shows what the table holds.

## System group (SNMPv2-MIB, scalars)

| Object | OID | Used for |
|---|---|---|
| sysDescr.0 | 1.3.6.1.2.1.1.1.0 | version probe; device description |
| sysObjectID.0 | 1.3.6.1.2.1.1.2.0 | vendor (enterprise number) |
| sysUpTime.0 | 1.3.6.1.2.1.1.3.0 | uptime |
| sysContact.0 | 1.3.6.1.2.1.1.4.0 | contact |
| sysName.0 | 1.3.6.1.2.1.1.5.0 | hostname as the device sees it |
| sysLocation.0 | 1.3.6.1.2.1.1.6.0 | location |
| ifNumber.0 | 1.3.6.1.2.1.2.1.0 | interface count (probe for IF-MIB) |

## IF-MIB (index = ifIndex)

| Column | OID | Value |
|---|---|---|
| ifDescr | 1.3.6.1.2.1.2.2.1.2 | description |
| ifSpeed | 1.3.6.1.2.1.2.2.1.5 | bits per second (32-bit, used when ifHighSpeed is missing) |
| ifPhysAddress | 1.3.6.1.2.1.2.2.1.6 | MAC, six octets |
| ifOperStatus | 1.3.6.1.2.1.2.2.1.8 | 1 up, 2 down, 3 testing, 5 dormant, 6 notPresent, 7 lowerLayerDown |
| ifName | 1.3.6.1.2.1.31.1.1.1.1 | port name (ge-0/0/1, Gi1/0/1) |
| ifHighSpeed | 1.3.6.1.2.1.31.1.1.1.15 | Mbps (preferred for speed) |
| ifAlias | 1.3.6.1.2.1.31.1.1.1.18 | operator description |

## BRIDGE-MIB and Q-BRIDGE-MIB (switching)

| Object | OID | Index | Value |
|---|---|---|---|
| dot1dTpFdbPort | 1.3.6.1.2.1.17.4.3.1.2 | MAC, six decimal octets | bridge port |
| dot1dBasePortIfIndex | 1.3.6.1.2.1.17.1.4.1.2 | bridge port | ifIndex |
| dot1qTpFdbPort | 1.3.6.1.2.1.17.7.1.2.2.1.2 | VLAN.MAC | bridge port (fallback) |

## IP-MIB ARP

| Object | OID | Index | Value |
|---|---|---|---|
| ipNetToMediaPhysAddress | 1.3.6.1.2.1.4.22.1.2 | ifIndex.IPv4 | MAC |

## LLDP-MIB (remote systems)

| Object | OID | Index | Value |
|---|---|---|---|
| lldpRemChassisId | 1.0.8802.1.1.2.1.4.1.1.5 | timeMark.localPort.remIndex | neighbour chassis ID (read, not yet exported) |
| lldpRemPortId | 1.0.8802.1.1.2.1.4.1.1.7 | timeMark.localPort.remIndex | neighbour port |
| lldpRemSysName | 1.0.8802.1.1.2.1.4.1.1.9 | timeMark.localPort.remIndex | neighbour name |

## ENTITY-MIB (inventory)

| Object | OID | Index | Value |
|---|---|---|---|
| entPhysicalName | 1.3.6.1.2.1.47.1.1.1.1.7 | entPhysicalIndex | component name |
| entPhysicalSerialNum | 1.3.6.1.2.1.47.1.1.1.1.11 | entPhysicalIndex | serial |
| entPhysicalModelName | 1.3.6.1.2.1.47.1.1.1.1.13 | entPhysicalIndex | model |

## ENTITY-SENSOR-MIB (readings)

| Object | OID | Index | Value |
|---|---|---|---|
| entPhySensorType | 1.3.6.1.2.1.99.1.1.1.1 | entPhysicalIndex | unit code (8 °C, 6 W, 10 RPM, 3 V AC, …) |
| entPhySensorScale | 1.3.6.1.2.1.99.1.1.1.2 | entPhysicalIndex | SI prefix enum (9 = units, 10 = kilo, 8 = milli) |
| entPhySensorPrecision | 1.3.6.1.2.1.99.1.1.1.3 | entPhysicalIndex | decimal places |
| entPhySensorValue | 1.3.6.1.2.1.99.1.1.1.4 | entPhysicalIndex | raw integer |

Reading = value × 10^((scale − 9) × 3) ÷ 10^precision. Implemented in `util.scaled`.

## MIB root probes

Each root is walked with one GETNEXT to see whether it answers. The root and label come from `oids.MIB_ROOTS`.

| Root | Label |
|---|---|
| 1.3.6.1.2.1.1 | SNMPv2-MIB (system) |
| 1.3.6.1.2.1.2 | IF-MIB (interfaces) |
| 1.3.6.1.2.1.31 | IF-MIB ifXTable |
| 1.3.6.1.2.1.4 | IP-MIB |
| 1.3.6.1.2.1.17 | BRIDGE-MIB |
| 1.3.6.1.2.1.25 | HOST-RESOURCES-MIB |
| 1.3.6.1.2.1.47 | ENTITY-MIB |
| 1.3.6.1.2.1.99 | ENTITY-SENSOR-MIB |
| 1.3.6.1.2.1.33 | UPS-MIB |
| 1.3.6.1.2.1.43 | PRINTER-MIB |
| 1.3.6.1.4.1 | Vendor enterprise MIBs |

## Enterprise numbers

`oids.PEN` maps the enterprise number (the seventh arc of sysObjectID, `1.3.6.1.4.1.<PEN>`) to a vendor. Current entries: Cisco 9, Juniper 2636, Huawei 2011, H3C 25506, HP ProCurve 11, HPE 232, Dell 674, Dell Force10 6027, Fortinet 12356, Extreme 1916, Aruba 14823, Brocade 1588, F5 3375, APC/Schneider 318, Check Point 2620, Netgear 4526. Unknown numbers show as `Enterprise <N>`.

## Adding an OID

1. Add the column or scalar to `oids.T` or `oids.SYS`, with a comment giving the MIB, the index and the value.
2. Read it in `core._collect` with `sess.walk(...)` (table) or `_try_get` (scalar).
3. Add the field to the report schema in [OUTPUT_FORMATS.md](OUTPUT_FORMATS.md) and to the exporters if it should appear in the output.
4. Add a row to the simulator data in `scripts/make_dummy_data.py` so the new field can be tested.
