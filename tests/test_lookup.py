from pathlib import Path
import json

from snmpaudit.lookup import classify, find

AUDITS = Path(__file__).resolve().parents[1] / "examples" / "dummy" / "audits"


def mapping(name="sw-acc-02"):
    return json.loads((AUDITS / f"{name}.json").read_text(encoding="utf-8"))["mapping"]


def test_classify():
    assert classify("10.20.11.5") == "ip"
    assert classify("00:1A:2B:3C:4D:5E") == "mac"
    assert classify("pc-finance-03") == "text"


def test_find_by_ip_mac_and_port():
    rows = mapping()
    target = next(r for r in rows if r["ip"])
    assert find(rows, target["ip"], "ip") == [target]
    assert find(rows, target["mac"].upper(), "mac") == [target]
    assert target in find(rows, target["ifname"], "port")


def test_find_by_hostname_substring():
    rows = mapping()
    named = next(r for r in rows if r["hostname"])
    assert named in find(rows, named["hostname"].split(".")[0], "host")


def test_no_match_returns_empty():
    assert find(mapping(), "203.0.113.250", "ip") == []
