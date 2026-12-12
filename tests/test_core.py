import pytest


def test_audit_unreachable_host_reports_error():
    pytest.importorskip("pysnmp")
    from snmpaudit.core import audit

    # TEST-NET-1 address; nothing answers, so the audit must fail cleanly.
    rep = audit("192.0.2.254", port=161, community="public", timeout=0.2, retries=0)
    assert rep["error"]
    assert rep["best_version"] is None
    assert rep["versions"]["v2c"].startswith("no response")
