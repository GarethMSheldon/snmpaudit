import pytest

from snmpaudit.util import mac_from_oid_suffix, normalize_mac, scaled


@pytest.mark.parametrize("raw,expected", [
    ("00:1A:2B:3C:4D:5E", "00:1a:2b:3c:4d:5e"),
    ("00-1a-2b-3c-4d-5e", "00:1a:2b:3c:4d:5e"),
    ("001a.2b3c.4d5e", "00:1a:2b:3c:4d:5e"),
    ("001a2b3c4d5e", "00:1a:2b:3c:4d:5e"),
    ("host-01", None),
    ("10.20.11.5", None),
    ("", None),
])
def test_normalize_mac(raw, expected):
    assert normalize_mac(raw) == expected


def test_mac_from_oid_suffix_uses_last_six_octets():
    assert mac_from_oid_suffix("5.0.94.0.1.2.3") == "00:5e:00:01:02:03"
    assert mac_from_oid_suffix("10.20.1") is None


def test_scaled_units_and_precision():
    assert scaled(235, 9, 0) == 235          # units, no precision
    assert scaled(3, 10, 0) == 3000          # kilo
    assert scaled(2350, 9, 1) == 235.0       # precision 1 -> divide by 10
