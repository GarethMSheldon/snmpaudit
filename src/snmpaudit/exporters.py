"""Render an audit report to JSON, CSV, Markdown, HTML and PDF.

Every renderer reads the same report dict; see docs/OUTPUT_FORMATS.md.
"""
import csv
import html
import io
import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

FORMATS = ("json", "csv", "md", "html", "pdf")

MAP_HEADERS = ["MAC", "IP", "Hostname", "Port", "ifIndex", "Alias", "Oper", "Mbps", "LLDP neighbor"]

CSV_TABLES = {  # suffix -> (report key, columns)
    "mapping": ("mapping", ["host", "mac", "ip", "hostname", "bridge_port", "ifindex", "ifname",
                            "alias", "oper", "speed_mbps", "lldp_neighbor", "lldp_remote_port"]),
    "interfaces": ("interfaces", ["host", "ifindex", "name", "descr", "alias", "oper",
                                  "speed_mbps", "mac"]),
    "sensors": ("sensors", ["host", "index", "name", "unit", "reading"]),
    "inventory": ("inventory", ["host", "index", "name", "model", "serial"]),
}


def map_row(r):
    return [r.get("mac"), r.get("ip"), r.get("hostname"), r.get("ifname"), r.get("ifindex"),
            r.get("alias"), r.get("oper"), r.get("speed_mbps"), r.get("lldp_neighbor")]


def summary(rep):
    rows = [("Host", f"{rep['host']}:{rep['port']}"), ("Audited", rep["audited_at"]),
            ("Best SNMP version", rep["best_version"] or "none"),
            ("Vendor", rep["vendor"] or "unknown"), ("Elapsed", f"{rep['elapsed_s']} s"),
            ("Interfaces", str(len(rep["interfaces"]))),
            ("Mapped endpoints", str(len(rep["mapping"])))]
    rows += [(f"sys {k}", v) for k, v in rep["system"].items() if v]
    return rows


def sections(rep):
    """Shared view model: [(title, headers, rows)] used by Markdown, HTML and PDF."""
    return [
        ("System", ["Field", "Value"], [[k, v] for k, v in rep["system"].items()]),
        ("SNMP versions", ["Version", "Result"], [[k, v] for k, v in rep["versions"].items()]),
        ("Inventory", ["Index", "Name", "Model", "Serial"],
         [[r["index"], r["name"], r["model"], r["serial"]] for r in rep["inventory"]]),
        ("Interfaces", ["ifIndex", "Name", "Alias", "Oper", "Mbps", "MAC"],
         [[r["ifindex"], r["name"], r["alias"], r["oper"], r["speed_mbps"], r["mac"]]
          for r in rep["interfaces"]]),
        ("Port / MAC / IP mapping", MAP_HEADERS, [map_row(r) for r in rep["mapping"]]),
        ("Sensor readings", ["Index", "Sensor", "Unit", "Reading"],
         [[r["index"], r["name"], r["unit"], r["reading"]] for r in rep["sensors"]]),
        ("MIB roots responding", ["MIB", "Root OID", "Sample", "Value"],
         [[r["mib"], r["root"], r["sample"], r["value"]] for r in rep["mibs"]]),
    ]


def to_json(rep):
    return json.dumps(rep, indent=2, default=str, ensure_ascii=False) + "\n"


def to_csv(rep, table):
    key, fields = CSV_TABLES[table]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    for r in rep.get(key, []):
        w.writerow({**r, "host": rep["host"]})
    return buf.getvalue()


def _md_table(headers, rows):
    def cell(v):
        return "" if v is None else str(v).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def to_markdown(rep):
    out = [f"# SNMP audit: {rep['host']}", ""]
    out += [f"- **{k}:** {v}" for k, v in summary(rep)] + [""]
    if rep.get("error"):
        out += [f"> **Error:** {rep['error']}", ""]
    for title, headers, rows in sections(rep):
        out += [f"## {title}", "", _md_table(headers, rows) if rows else "_none_", ""]
    return "\n".join(out)


def to_html(rep):
    def table(headers, rows):
        head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
        body = "".join("<tr>" + "".join(
            f"<td>{html.escape('' if c is None else str(c))}</td>" for c in r) + "</tr>" for r in rows)
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    css = ("body{font-family:system-ui,sans-serif;margin:2rem;color:#1d2330}"
           "table{border-collapse:collapse;margin-bottom:2rem;font-size:13px}"
           "th,td{border:1px solid #ccd;padding:4px 8px;text-align:left}"
           "th{background:#eef1f7}h2{margin-top:2rem}")
    parts = [f"<h1>SNMP audit: {html.escape(rep['host'])}</h1>",
             "<ul>" + "".join(f"<li><b>{html.escape(k)}:</b> {html.escape(str(v))}</li>"
                              for k, v in summary(rep)) + "</ul>"]
    if rep.get("error"):
        parts.append(f"<p style='color:#b00'><b>Error:</b> {html.escape(rep['error'])}</p>")
    for title, headers, rows in sections(rep):
        parts.append(f"<h2>{html.escape(title)}</h2>" + (table(headers, rows) if rows else "<p><i>none</i></p>"))
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>SNMP audit {html.escape(rep['host'])}</title><style>{css}</style></head>"
            "<body>" + "".join(parts) + "</body></html>\n")


def to_pdf(rep, path):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise RuntimeError("PDF export needs reportlab: pip install 'snmpaudit[pdf]'") from exc

    st = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=st["BodyText"], fontSize=7, leading=8.5)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=28, rightMargin=28,
                            topMargin=28, bottomMargin=28, title=f"SNMP audit {rep['host']}")
    story = [Paragraph(f"SNMP audit: {escape(rep['host'])}", st["Title"])]
    story += [Paragraph(f"<b>{escape(k)}:</b> {escape(str(v))}", st["Normal"]) for k, v in summary(rep)]
    story.append(Spacer(1, 10))
    if rep.get("error"):
        story.append(Paragraph(f"<font color='red'>Error: {escape(rep['error'])}</font>", st["Normal"]))
    for title, headers, rows in sections(rep):
        story.append(Paragraph(escape(title), st["Heading2"]))
        if not rows:
            story.append(Paragraph("<i>none</i>", st["Normal"]))
            continue
        data = [[Paragraph(escape(str(h)), head) for h in headers]]
        data += [[Paragraph(escape("" if c is None else str(c)), cell) for c in r] for r in rows]
        t = Table(data, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2f4a6d")),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story += [t, Spacer(1, 10)]
    doc.build(story)


def _safe(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def _write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def export(rep, out_dir, formats=FORMATS, stem=None):
    """Write the requested formats into out_dir. Returns the list of files written."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    base = stem or _safe(f"{rep['host']}_{rep['audited_at']}")
    written = []
    for fmt in formats:
        if fmt == "json":
            written.append(_write(out / f"{base}.json", to_json(rep)))
        elif fmt == "csv":
            for table in CSV_TABLES:
                written.append(_write(out / f"{base}_{table}.csv", to_csv(rep, table)))
        elif fmt == "md":
            written.append(_write(out / f"{base}.md", to_markdown(rep)))
        elif fmt == "html":
            written.append(_write(out / f"{base}.html", to_html(rep)))
        elif fmt == "pdf":
            path = out / f"{base}.pdf"
            to_pdf(rep, path)
            written.append(path)
        else:
            raise ValueError(f"unknown format: {fmt}")
    return written
