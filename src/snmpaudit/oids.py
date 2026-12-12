"""Reference OIDs and lookup tables. Extend these to add MIBs or vendors.

Table entries are column OIDs. A walk appends the row index to the column OID,
so the index is the suffix of every returned OID.
"""

SYS = {  # scalar objects (instance .0)
    "descr": "1.3.6.1.2.1.1.1.0",
    "objid": "1.3.6.1.2.1.1.2.0",
    "uptime": "1.3.6.1.2.1.1.3.0",
    "contact": "1.3.6.1.2.1.1.4.0",
    "name": "1.3.6.1.2.1.1.5.0",
    "location": "1.3.6.1.2.1.1.6.0",
    "ifnumber": "1.3.6.1.2.1.2.1.0",
}

T = {  # table columns
    # IF-MIB / IF-MIB ifXTable: index = ifIndex
    "ifDescr": "1.3.6.1.2.1.2.2.1.2",
    "ifSpeed": "1.3.6.1.2.1.2.2.1.5",
    "ifPhysAddress": "1.3.6.1.2.1.2.2.1.6",
    "ifOperStatus": "1.3.6.1.2.1.2.2.1.8",
    "ifName": "1.3.6.1.2.1.31.1.1.1.1",
    "ifHighSpeed": "1.3.6.1.2.1.31.1.1.1.15",
    "ifAlias": "1.3.6.1.2.1.31.1.1.1.18",
    # BRIDGE-MIB: index = MAC (decimal octets); value = bridge port
    "dot1dTpFdbPort": "1.3.6.1.2.1.17.4.3.1.2",
    # BRIDGE-MIB: index = bridge port; value = ifIndex
    "dot1dBasePortIfIndex": "1.3.6.1.2.1.17.1.4.1.2",
    # Q-BRIDGE-MIB (VLAN-aware switches): index = VLAN.MAC
    "dot1qTpFdbPort": "1.3.6.1.2.1.17.7.1.2.2.1.2",
    # IP-MIB ARP: index = ifIndex.IPv4; value = MAC
    "arpPhys": "1.3.6.1.2.1.4.22.1.2",
    # LLDP-MIB: index = timeMark.localPort.remIndex
    "lldpRemChassisId": "1.0.8802.1.1.2.1.4.1.1.5",
    "lldpRemPortId": "1.0.8802.1.1.2.1.4.1.1.7",
    "lldpRemSysName": "1.0.8802.1.1.2.1.4.1.1.9",
    # ENTITY-MIB: index = entPhysicalIndex
    "entPhysicalName": "1.3.6.1.2.1.47.1.1.1.1.7",
    "entPhysicalModelName": "1.3.6.1.2.1.47.1.1.1.1.13",
    "entPhysicalSerialNum": "1.3.6.1.2.1.47.1.1.1.1.11",
    # ENTITY-SENSOR-MIB: index = entPhysicalIndex
    "entPhySensorType": "1.3.6.1.2.1.99.1.1.1.1",
    "entPhySensorScale": "1.3.6.1.2.1.99.1.1.1.2",
    "entPhySensorPrecision": "1.3.6.1.2.1.99.1.1.1.3",
    "entPhySensorValue": "1.3.6.1.2.1.99.1.1.1.4",
}

MIB_ROOTS = {  # probed with a one-row walk to show which MIBs answer
    "1.3.6.1.2.1.1": "SNMPv2-MIB (system)",
    "1.3.6.1.2.1.2": "IF-MIB (interfaces)",
    "1.3.6.1.2.1.31": "IF-MIB ifXTable (64-bit counters, aliases)",
    "1.3.6.1.2.1.4": "IP-MIB (ARP, routes)",
    "1.3.6.1.2.1.17": "BRIDGE-MIB (switching, FDB)",
    "1.3.6.1.2.1.25": "HOST-RESOURCES-MIB (cpu/mem/disk)",
    "1.3.6.1.2.1.47": "ENTITY-MIB (inventory)",
    "1.3.6.1.2.1.99": "ENTITY-SENSOR-MIB (temp/power/fan)",
    "1.3.6.1.2.1.33": "UPS-MIB",
    "1.3.6.1.2.1.43": "PRINTER-MIB",
    "1.3.6.1.4.1": "Vendor enterprise MIBs",
}

PEN = {  # enterprise number -> vendor (from sysObjectID 1.3.6.1.4.1.<PEN>)
    9: "Cisco", 2636: "Juniper", 2011: "Huawei", 25506: "H3C", 11: "HP ProCurve",
    232: "HPE", 674: "Dell", 6027: "Dell Force10", 12356: "Fortinet", 1916: "Extreme",
    14823: "Aruba", 1588: "Brocade", 3375: "F5", 318: "APC/Schneider", 2620: "Check Point",
    4526: "Netgear",
}

OPER_STATUS = {1: "up", 2: "down", 3: "testing", 4: "unknown", 5: "dormant",
               6: "notPresent", 7: "lowerLayerDown"}

SENSOR_UNITS = {1: "other", 3: "V AC", 4: "V DC", 5: "A", 6: "W", 7: "Hz",
                8: "°C", 9: "%RH", 10: "RPM", 14: "dBm"}
