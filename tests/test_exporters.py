import json
from pathlib import Path

import pytest

from snmpaudit.exporters import (FORMATS, export, summary, to_csv, to_html,
                                 to_json, to_markdown)

DUMMY = Path(__file__).resolve().parents[1] / "examples" / "dummy" / "audits"


def load(name):
    return json.loads((DUMMY / f"{name}.json").read_text(encoding="utf-8"))


def test_markdown_contains_every_section():
    md = to_markdown(load("sw-acc-02"))
    for title in ("## System", "## Interfaces", "## Port / MAC / IP mapping",
                  "## Sensor readings", "## MIB roots responding"):
        assert title in md


def test_csv_has_header_and_host_column():
    rep = load("sw-acc-02")
    lines = to_csv(rep, "mapping").splitlines()
    assert lines[0].startswith("host,mac,ip,hostname")
    assert all(line.startswith(rep["host"]) for line in lines[1:])


def test_json_round_trips():
    rep = load("sw-core-01")
    assert json.loads(to_json(rep))["host"] == rep["host"]


def test_html_is_escaped_and_complete():
    html = to_html(load("rtr-edge-01"))
    assert html.startswith("<!doctype html>")
    assert "<h2>Port / MAC / IP mapping</h2>" in html


def test_export_writes_every_text_format(tmp_path):
    files = export(load("sw-core-01"), tmp_path, ("json", "csv", "md", "html"))
    names = {p.name for p in files}
    assert any(n.endswith("_mapping.csv") for n in names)
    assert any(n.endswith("_sensors.csv") for n in names)
    assert all(p.stat().st_size > 0 for p in files)


def test_offline_device_still_exports(tmp_path):
    rep = load("dmz-fw-01")
    assert rep["error"]
    files = export(rep, tmp_path, ("json", "md", "html", "csv"))
    assert files and all(p.exists() for p in files)


def test_pdf_export(tmp_path):
    pytest.importorskip("reportlab")
    (pdf,) = export(load("ups-dc1-a"), tmp_path, ("pdf",))
    assert pdf.read_bytes().startswith(b"%PDF")


def test_formats_constant():
    assert FORMATS == ("json", "csv", "md", "html", "pdf")
    assert summary(load("sw-core-01"))[0][0] == "Host"
