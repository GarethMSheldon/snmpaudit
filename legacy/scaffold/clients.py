"""Choose a backend: simulated (dummy profiles) or real pysnmp sessions."""
from __future__ import annotations

from .dummy import DummyClient, load_profiles


def build_clients(host, port=161, community="public", v3_user="", v3_auth="",
                  v3_priv="", dummy=False):
    """Return {"v1": client, "v2c": client, "v3": client} for audit.collect()."""
    if dummy:
        profiles = load_profiles()
        if host not in profiles:
            raise ValueError(f"no dummy profile for {host}; known: {', '.join(profiles)}")
        p = profiles[host]
        return {v: DummyClient(p, v) for v in ("v1", "v2c", "v3")}

    from .snmp_client import RealSnmpClient  # imported lazily: pysnmp is only needed here

    clients = {v: RealSnmpClient(host, port, version=v, community=community)
               for v in ("v1", "v2c")}
    if v3_user:
        clients["v3"] = RealSnmpClient(host, port, version="v3", user=v3_user,
                                       auth_key=v3_auth, priv_key=v3_priv)
    return clients
