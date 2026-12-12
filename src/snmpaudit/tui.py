"""Textual TUI: audit a device, browse tables, search the mapping, export."""
import os
from pathlib import Path

from textual import work
from textual.app import App
from textual.containers import Horizontal
from textual.widgets import (Button, DataTable, Footer, Header, Input, Static,
                             TabbedContent, TabPane)

from .core import audit
from .exporters import MAP_HEADERS, export, map_row, summary
from .lookup import find


def _s(v):
    return "" if v is None else str(v)


class SnmpAuditApp(App):
    TITLE = "snmpaudit"
    CSS = """
    #form { height: auto; padding: 0 1; }
    #form Input { width: 1fr; }
    #form Button { width: 14; }
    TabbedContent { height: 1fr; }
    #status { height: 1; padding: 0 1; background: $panel; }
    """
    BINDINGS = [
        ("ctrl+r", "audit", "Audit"),
        ("ctrl+f", "search", "Search mapping"),
        ("ctrl+e", "export", "Export"),
        ("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.report = None

    def compose(self):
        yield Header()
        with Horizontal(id="form"):
            yield Input(placeholder="host / IP", id="host")
            yield Input("161", id="port", type="integer", max_length=5)
            yield Input(os.environ.get("SNMP_COMMUNITY", "public"), id="community", password=True)
            yield Button("Audit", id="go", variant="success")
        with TabbedContent(id="tabs"):
            with TabPane("Overview", id="t-ov"):
                yield DataTable(id="overview")
            with TabPane("Mapping", id="t-map"):
                yield Input(placeholder="find: IP, MAC, hostname, port, alias ...", id="search")
                yield DataTable(id="mapping")
            with TabPane("Interfaces", id="t-if"):
                yield DataTable(id="ifaces")
            with TabPane("Sensors", id="t-sen"):
                yield DataTable(id="sensors")
            with TabPane("Inventory", id="t-inv"):
                yield DataTable(id="inventory")
        yield Static("Enter a host, then press Audit (Ctrl+R).", id="status")
        yield Footer()

    def on_mount(self):
        self.query_one("#host", Input).focus()

    # --- helpers -----------------------------------------------------------
    def _status(self, text):
        self.query_one("#status", Static).update(text)

    def _table(self, tid, headers, rows):
        t = self.query_one(f"#{tid}", DataTable)
        t.clear(columns=True)
        t.add_columns(*headers)
        t.add_rows([[_s(c) for c in r] for r in rows])

    def _fill_mapping(self, rows):
        self._table("mapping", MAP_HEADERS, [map_row(r) for r in rows])

    def _show(self, rep):
        self.report = rep
        if rep.get("error"):
            self._table("overview", ["Field", "Value"], [["Error", rep["error"]]])
            self._status(rep["error"])
            return
        self._table("overview", ["Field", "Value"], summary(rep))
        self._fill_mapping(rep["mapping"])
        self._table("ifaces", ["ifIndex", "Name", "Alias", "Oper", "Mbps", "MAC"],
                    [[r["ifindex"], r["name"], r["alias"], r["oper"], r["speed_mbps"], r["mac"]]
                     for r in rep["interfaces"]])
        self._table("sensors", ["Index", "Sensor", "Unit", "Reading"],
                    [[r["index"], r["name"], r["unit"], r["reading"]] for r in rep["sensors"]])
        self._table("inventory", ["Index", "Name", "Model", "Serial"],
                    [[r["index"], r["name"], r["model"], r["serial"]] for r in rep["inventory"]])
        self._status(f"Done: {len(rep['mapping'])} mapped, {len(rep['sensors'])} sensors, "
                     f"SNMP {rep['best_version']}, {rep['elapsed_s']} s")

    # --- events and actions ------------------------------------------------
    def on_button_pressed(self, event):
        if event.button.id == "go":
            self.action_audit()

    def on_input_submitted(self, event):
        if event.input.id == "host":
            self.action_audit()

    def on_input_changed(self, event):
        if event.input.id == "search":
            q = event.value.strip()
            mapping = self.report["mapping"] if self.report else []
            self._fill_mapping(find(mapping, q) if q else mapping)

    def action_audit(self):
        host = self.query_one("#host", Input).value.strip()
        if not host:
            self._status("Enter a host first.")
            return
        try:
            port = int(self.query_one("#port", Input).value or 161)
        except ValueError:
            self._status("Port must be a number.")
            return
        community = self.query_one("#community", Input).value
        self._status(f"Auditing {host} ...")
        self._run_audit(host, port, community)

    @work(thread=True, exclusive=True)
    def _run_audit(self, host, port, community):
        try:
            rep = audit(host, port, community, resolve_names=True,
                        log=lambda m: self.call_from_thread(self._status, f"{host}: {m}"))
        except Exception as exc:  # keep the UI alive on unexpected pysnmp errors
            rep = {"error": f"{type(exc).__name__}: {exc}"}
        self.call_from_thread(self._show, rep)

    def action_search(self):
        self.query_one("#tabs", TabbedContent).active = "t-map"
        self.query_one("#search", Input).focus()

    def action_export(self):
        if not self.report or self.report.get("error"):
            self._status("Nothing to export yet.")
            return
        try:
            paths = export(self.report, Path("reports"), ("json", "csv", "md", "html", "pdf"))
        except RuntimeError as exc:
            self._status(str(exc))
            return
        self._status(f"Exported {len(paths)} files to ./reports/")
