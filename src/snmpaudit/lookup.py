"""Find an endpoint in an audit mapping by IP, MAC, hostname, or port."""
import ipaddress

from .util import normalize_mac


def classify(query):
    try:
        ipaddress.ip_address(query.strip())
        return "ip"
    except ValueError:
        pass
    return "mac" if normalize_mac(query) else "text"


def _port_match(row, q):
    cands = [row.get("ifname"), row.get("alias"), row.get("ifindex"), row.get("bridge_port")]
    return any(q == str(c).lower() for c in cands if c not in (None, ""))


def find(mapping, query, by="auto"):
    """Return mapping rows matching query. by: auto | ip | mac | host | port | text."""
    q = query.strip().lower()
    kind = classify(q) if by == "auto" else by
    if kind == "mac":
        q = normalize_mac(q) or q
    hits = []
    for row in mapping:
        if kind == "ip":
            ok = row.get("ip") == q
        elif kind == "mac":
            ok = row.get("mac") == q
        elif kind == "port":
            ok = _port_match(row, q)
        elif kind == "host":
            ok = any(q in str(row.get(k) or "").lower() for k in ("hostname", "lldp_neighbor"))
        else:  # text: any field
            ok = any(q in str(v).lower() for v in row.values() if v not in (None, ""))
        if ok:
            hits.append(row)
    return hits
