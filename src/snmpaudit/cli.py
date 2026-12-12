"""Command-line interface: audit, lookup, demo and tui subcommands."""
import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .exporters import FORMATS, export
from .lookup import find

REPO_DUMMY = Path(__file__).resolve().parents[2] / "examples" / "dummy"


def _formats(text):
    picked = [x.strip() for x in text.split(",") if x.strip()]
    bad = [x for x in picked if x not in FORMATS]
    if bad:
        raise argparse.ArgumentTypeError(f"unknown format(s) {bad}; choose from {','.join(FORMATS)}")
    return picked


def cmd_audit(a):
    from .core import audit  # imported lazily so lookup/demo work without pysnmp
    v3 = {"user": a.v3_user, "auth_key": a.v3_auth, "priv_key": a.v3_priv} if a.v3_user else None
    log = (lambda m: print(f"  {m}", file=sys.stderr)) if a.verbose else None
    rep = audit(a.host, a.port, a.community, v3, a.timeout, a.retries, a.resolve_names, log)
    if rep["error"]:
        print(f"ERROR: {rep['error']}", file=sys.stderr)
        return 1
    for p in export(rep, a.out, a.formats):
        print(p)
    print(f"{len(rep['mapping'])} mapping rows, {len(rep['sensors'])} sensors, "
          f"{len(rep['interfaces'])} interfaces in {rep['elapsed_s']} s")
    return 0


def cmd_lookup(a):
    hits = []
    for f in a.reports:
        rep = json.loads(Path(f).read_text(encoding="utf-8"))
        for row in find(rep.get("mapping", []), a.query, a.by):
            hits.append({"host": rep["host"], **row})
    if a.json:
        print(json.dumps(hits, indent=2, ensure_ascii=False))
    elif not hits:
        print("no match")
    else:
        for h in hits:
            print(f"{h['host']:<16} ip={h.get('ip') or '-':<15} mac={h['mac']}  "
                  f"port={h.get('ifname') or '-'}  alias={h.get('alias') or '-'}  "
                  f"name={h.get('hostname') or h.get('lldp_neighbor') or '-'}")
    return 0 if hits else 1


def cmd_demo(a):
    files = sorted((Path(a.data) / "audits").glob("*.json"))
    if not files:
        print(f"no audit files found in {a.data}/audits", file=sys.stderr)
        return 1
    for f in files:
        for p in export(json.loads(f.read_text(encoding="utf-8")), a.out, a.formats):
            print(p)
    print(f"demo: {len(files)} devices exported to {a.out}")
    return 0


def cmd_tui(a):
    from .tui import SnmpAuditApp
    SnmpAuditApp().run()
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="snmpaudit",
                                description="Read-only SNMP audit for DC and network engineers.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("audit", help="audit one device and export reports")
    a.add_argument("host")
    a.add_argument("-p", "--port", type=int, default=161)
    a.add_argument("-c", "--community", default=os.environ.get("SNMP_COMMUNITY", "public"),
                   help="v1/v2c community (default: $SNMP_COMMUNITY or 'public')")
    a.add_argument("--v3-user")
    a.add_argument("--v3-auth", help="auth key (or leave off and use env SNMP_V3_AUTH)",
                   default=os.environ.get("SNMP_V3_AUTH"))
    a.add_argument("--v3-priv", default=os.environ.get("SNMP_V3_PRIV"))
    a.add_argument("-t", "--timeout", type=float, default=2)
    a.add_argument("-r", "--retries", type=int, default=1)
    a.add_argument("--resolve-names", action="store_true", help="reverse-DNS IPs into hostnames")
    a.add_argument("-f", "--formats", type=_formats, default=list(FORMATS),
                   help="comma list of: " + ",".join(FORMATS))
    a.add_argument("-o", "--out", default="reports")
    a.add_argument("-v", "--verbose", action="store_true")
    a.set_defaults(func=cmd_audit)

    l = sub.add_parser("lookup", help="find an endpoint by IP, MAC, hostname or port")
    l.add_argument("query")
    l.add_argument("reports", nargs="+", help="one or more audit JSON files")
    l.add_argument("--by", default="auto", choices=["auto", "ip", "mac", "host", "port", "text"])
    l.add_argument("--json", action="store_true")
    l.set_defaults(func=cmd_lookup)

    d = sub.add_parser("demo", help="export the bundled dummy audits (no network needed)")
    d.add_argument("--data", default=str(REPO_DUMMY))
    d.add_argument("-f", "--formats", type=_formats, default=list(FORMATS))
    d.add_argument("-o", "--out", default="examples/sample_output")
    d.set_defaults(func=cmd_demo)

    t = sub.add_parser("tui", help="open the terminal UI")
    t.set_defaults(func=cmd_tui)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except RuntimeError as exc:  # e.g. PDF requested without reportlab
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
