"""Pure helpers (no network, no pysnmp) so they are easy to unit test."""
import re

_MAC_RE = re.compile(
    r"^(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}$"   # 00:1a:2b:3c:4d:5e or 00-1a-...
    r"|^(?:[0-9a-f]{4}\.){2}[0-9a-f]{4}$"    # 001a.2b3c.4d5e (Cisco style)
    r"|^[0-9a-f]{12}$",                       # 001a2b3c4d5e
    re.IGNORECASE,
)


def normalize_mac(value):
    """Return 'aa:bb:cc:dd:ee:ff' (lowercase) for any common MAC spelling, else None."""
    s = str(value or "").strip()
    if not _MAC_RE.match(s):
        return None
    digits = re.sub(r"[^0-9a-fA-F]", "", s).lower()
    return ":".join(digits[i:i + 2] for i in range(0, 12, 2))


def mac_from_bytes(raw):
    """Six raw octets -> 'aa:bb:...'. Anything else -> None."""
    if raw is None or len(raw) != 6:
        return None
    return ":".join(f"{b:02x}" for b in raw)


def mac_from_oid_suffix(suffix):
    """FDB and ARP tables index by MAC in decimal, e.g. '...0.94.0.1.2.3' -> '00:5e:00:01:02:03'."""
    parts = str(suffix).split(".")
    if len(parts) < 6 or not all(p.isdigit() and int(p) < 256 for p in parts[-6:]):
        return None
    return ":".join(f"{int(p):02x}" for p in parts[-6:])


def scaled(raw, scale, precision):
    """ENTITY-SENSOR-MIB: value * 10^((scale - 9) * 3) / 10^precision.

    scale uses the entPhySensorScale enum: 9 = units, 10 = kilo, 8 = milli, ...
    """
    return int(raw) * 10 ** ((int(scale) - 9) * 3) / 10 ** int(precision)
