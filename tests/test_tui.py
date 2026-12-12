import asyncio
import json
from pathlib import Path

import pytest

pytest.importorskip("textual")

from snmpaudit.tui import SnmpAuditApp  # noqa: E402

AUDIT = Path(__file__).resolve().parents[1] / "examples" / "dummy" / "audits" / "sw-acc-02.json"


def test_tui_shows_report_and_filters_mapping():
    rep = json.loads(AUDIT.read_text(encoding="utf-8"))

    async def run():
        app = SnmpAuditApp()
        async with app.run_test() as pilot:
            app._show(rep)
            await pilot.pause()
            table = app.query_one("#mapping")
            assert table.row_count == len(rep["mapping"])
            app.query_one("#search").value = "10.20.11"
            await pilot.pause()
            assert 0 < table.row_count < len(rep["mapping"])

    asyncio.run(run())
