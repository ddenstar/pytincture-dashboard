import asyncio

import js
import widget
from wapyt import (CellConfig, ColumnConfig, DataTableConfig, LayoutConfig, MainWindow, message)

import shell
from dashboard_backend import DashboardData

TABS = [("all", "All", None), ("validated", "Validated", "Validated"),
        ("review", "Needs review", "Needs review"), ("error", "Error", "Error")]
DOT = {"ok": "#3f7d4e", "warn": "#b07a1a", "err": "#b3261e"}
STATUS_DOT = {"Validated": "ok", "Needs review": "warn", "Error": "err"}


def dot(kind):
    return f"<span class='dot' style='background:{DOT[kind]}'></span>"


class datasets(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="toolbar", height=56, css="pad"),
            CellConfig(id="work", grow=1, cols=[
                CellConfig(id="table", grow=1, css="pad-left"),
                CellConfig(id="detail", width=392, css="pad-detail"),
            ]),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "datasets", "Datasets", responsive=True)
        js.document.head.appendChild(self._style(
            ".pad-left{padding:0 0 24px 32px}.pad-detail{padding:0 32px 24px 24px}"))
        self.backend = DashboardData()
        self.all_rows = []
        self.tab = "all"
        self.selected = []

        self.table = self.add_datatable("table", DataTableConfig(
            columns=[
                ColumnConfig(id="name", header="Dataset"),
                ColumnConfig(id="source", header="Source", css="mono"),
                ColumnConfig(id="records", header="Records", align="right", sort_by="records_num", width=100),
                ColumnConfig(id="status", header="Status", cell_class_by="status_class", width=150),
                ColumnConfig(id="updated", header="Last updated", css="mono", width=150),
            ],
            rows=[],
            selection="multi",
            filterable=True,
            filter_placeholder="Filter datasets",
            resizable_columns=True,
            sort_by="updated",
            sort_dir="desc",
        ))
        self.table.on_select(self.on_select)
        self.show_empty_detail()
        asyncio.ensure_future(self.load_rows())

    def _style(self, css):
        style = js.document.createElement("style")
        style.textContent = css
        return style

    # ---------- data
    async def load_rows(self):
        self.all_rows = await self.backend.datasets_async()
        self.show_tab(self.tab)

    def show_tab(self, tab):
        self.tab = tab
        status = dict((t[0], t[2]) for t in TABS)[tab]
        rows = self.all_rows if status is None else [r for r in self.all_rows if r["status"] == status]
        self.table.set_rows(rows)
        self.selected = []
        self.draw_toolbar()

    # ---------- toolbar: tabs, or the bulk-action bar when rows are selected
    def draw_toolbar(self):
        if self.selected:
            n = len(self.selected)
            self.attach_html("toolbar", (
                f"<div class='tabs'><div class='bulk' style='flex:1'><b>{n} selected</b>"
                "<button id='bulk-validate'>Validate</button><button id='bulk-export'>Export CSV</button>"
                "<button id='bulk-delete'>Delete</button><span class='grow'></span>"
                "<button id='bulk-clear' class='mut'>Clear selection</button></div></div>"))
            shell.on_click(self, "bulk-validate", lambda: asyncio.ensure_future(self.revalidate(self.selected)))
            shell.on_click(self, "bulk-export", self.export_selected)
            shell.on_click(self, "bulk-delete", lambda: asyncio.ensure_future(self.delete(self.selected)))
            shell.on_click(self, "bulk-clear", self.clear_selection)
            return
        counts = {key: sum(1 for r in self.all_rows if status is None or r["status"] == status)
                  for key, _label, status in TABS}
        buttons = "".join(
            f"<button id='tab-{key}' class='{'on' if key == self.tab else ''}'>{label} {counts[key]}</button>"
            for key, label, _status in TABS)
        self.attach_html("toolbar", f"<div class='tabs'><h2>Datasets</h2>{buttons}</div>")
        for key, _label, _status in TABS:
            shell.on_click(self, f"tab-{key}", lambda k=key: self.show_tab(k))

    def clear_selection(self):
        self.table.clear_selection()
        self.selected = []
        self.draw_toolbar()

    def on_select(self, payload):
        self.selected = list(payload.get("ids") or [])
        self.draw_toolbar()
        current = payload.get("id") if payload.get("id") in self.selected else (self.selected[-1] if self.selected else None)
        if current:
            asyncio.ensure_future(self.show_detail(current))
        else:
            self.show_empty_detail()

    # ---------- detail panel
    def show_empty_detail(self):
        self.attach_html("detail", "<div class='panel'><div class='empty'>Select a dataset to see its details.</div></div>")

    async def show_detail(self, dataset_id):
        d = await self.backend.dataset_detail_async(dataset_id=dataset_id)
        if not d:
            self.show_empty_detail()
            return
        checks = "".join(
            f"<div class='kv'>{dot(k)}<span>{label}</span><span class='grow'></span>"
            f"<span class='m {'mut' if k == 'ok' else ''}'>{result}</span></div>"
            for k, label, result in d["checks"])
        issues = sum(1 for c in d["checks"] if c[0] != "ok")
        schema = ""
        if d["schema"]:
            rows = "".join(f"<tr><td>{n}</td><td class='t'>{t}</td><td class='r'>{p}</td></tr>" for n, t, p in d["schema"])
            schema = (f"<div class='sec'><h3>Schema <span>{d['columns']} columns</span></h3>"
                      f"<table class='schema'><tr><th>Column</th><th>Type</th><th class='r'>Nulls</th></tr>{rows}</table></div>")
        self.attach_html("detail", f"""
<div class='panel'>
  <div class='sec'>
    <div class='title'>{d['name']}<button class='close' id='detail-close'>✕</button></div>
    <div class='sub'>{d['id']} · {d['source']}</div>
    <div class='kv'>{dot(STATUS_DOT[d['status']])}<span>{d['status']}</span>
      <span class='m mut'>· updated {d['updated']}</span></div>
  </div>
  <div class='sec'><div class='stats'>
    <div><div class='l'>Records</div><div class='v'>{d['records']}</div></div>
    <div><div class='l'>Flagged</div><div class='v'>{d['flagged']}<small>{d['flagged_share']}</small></div></div>
    <div><div class='l'>Columns</div><div class='v'>{d['columns']}</div></div>
    <div><div class='l'>File size</div><div class='v'>{d['size']}</div></div>
  </div></div>
  <div class='sec'><h3>Validation checks <span>{len(d['checks'])} checks · {issues} issues</span></h3>{checks}</div>
  {schema}
  <div class='actions'>
    <button class='btn primary' id='act-open'>Open records</button>
    <div class='row2'><button class='btn' id='act-validate'>Re-validate</button>
      <button class='btn' id='act-export'>Export CSV</button></div>
    <button class='linkbtn danger' id='act-delete'>Delete dataset</button>
  </div>
</div>""")
        shell.on_click(self, "detail-close", self.clear_and_close)
        shell.on_click(self, "act-open", lambda: shell.go_to("records", f"?dataset={dataset_id}"))
        shell.on_click(self, "act-validate", lambda: asyncio.ensure_future(self.revalidate([dataset_id])))
        shell.on_click(self, "act-export", self.export_selected)
        shell.on_click(self, "act-delete", lambda: asyncio.ensure_future(self.delete([dataset_id])))

    def clear_and_close(self):
        self.clear_selection()
        self.show_empty_detail()

    # ---------- actions
    def export_selected(self):
        count = self.table.export_csv("datasets.csv", selected_only=True)
        message.toast(f"Exported {count} dataset(s) to datasets.csv")

    async def revalidate(self, ids):
        await self.backend.revalidate_async(dataset_ids=list(ids))
        message.toast(f"Re-validated {len(ids)} dataset(s)")
        keep = list(ids)
        await self.load_rows()
        if len(keep) == 1:
            await self.show_detail(keep[0])

    async def delete(self, ids):
        ids = list(ids)
        ok = await message.confirm(f"Delete {len(ids)} dataset(s)? This cannot be undone.",
                                   title="Delete datasets", ok_text="Delete", danger=True)
        if not ok:
            return
        await self.backend.delete_datasets_async(dataset_ids=ids)
        message.toast(f"Deleted {len(ids)} dataset(s)")
        self.show_empty_detail()
        await self.load_rows()
