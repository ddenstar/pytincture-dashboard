import asyncio

import js
import widget
from wapyt import (CellConfig, ColumnConfig, DataTableConfig, LayoutConfig, MainWindow, message)

import shell
from dashboard_backend import DashboardData

FILTERS = [("all", "All", None), ("valid", "Valid", "#3f7d4e"), ("warn", "Missing values", "#b07a1a"),
           ("dup", "Duplicates", "#8c8b85"), ("err", "Out of range", "#b3261e"), ("excluded", "Excluded", None)]
DOT = {"err": "#b3261e", "warn": "#b07a1a", "dup": "#8c8b85", "ok": "#3f7d4e"}


def dot(color):
    return f"<span class='dot' style='background:{color}'></span>"


class records(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="toolbar", height=96, css="pad"),
            CellConfig(id="work", grow=1, cols=[
                CellConfig(id="table", grow=1, css="pad-left"),
                CellConfig(id="detail", width=372, css="pad-detail"),
            ]),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "records", "Records", responsive=True)
        style = js.document.createElement("style")
        style.textContent = ".pad-left{padding:0 0 24px 32px}.pad-detail{padding:0 32px 24px 24px}"
        js.document.head.appendChild(style)
        self.backend = DashboardData()
        self.show = "all"
        self.current = None
        self.datasets = []

        # Which dataset to open: ?dataset=DS-0156 in the address, else the first one.
        params = js.URLSearchParams.new(js.window.location.search)
        self.dataset_id = params.get("dataset") or ""

        cols = [("n", "#", 36), ("claim_id", "claim_id", 96), ("patient_id", "patient_id", 84),
                ("service_date", "service_date", 92), ("payer_code", "payer_code", 84)]
        self.table = self.add_datatable("table", DataTableConfig(
            columns=[ColumnConfig(id=c, header=h, width=w, css="mono", cell_class_by=f"{c}_class") for c, h, w in cols]
            + [ColumnConfig(id="amount_billed", header="amount_billed", width=96, align="right", css="mono",
                            sort_by="amount_num", cell_class_by="amount_billed_class"),
               ColumnConfig(id="issue", header="Issue", width=152, cell_class_by="issue_class")],
            rows=[],
            selection="single",
            filterable=True,
            filter_placeholder="Search records",
            sort_by="n",
        ))
        self.table.on_select(self.on_select)
        self.show_empty_detail()
        asyncio.ensure_future(self.start())

    async def start(self):
        self.datasets = await self.backend.dataset_list_async()
        ids = [d["id"] for d in self.datasets if d["records"]]
        if self.dataset_id not in ids:
            self.dataset_id = ids[0] if ids else ""
        await self.load_rows()

    # ---------- data
    async def load_rows(self):
        data = await self.backend.records_async(dataset_id=self.dataset_id, show=self.show)
        if not data:
            self.attach_html("toolbar", "<div class='picker'>No dataset to show.</div>")
            return
        self.table.set_rows(data["rows"])
        self.draw_toolbar(data)

    def draw_toolbar(self, data):
        options = "".join(
            f"<option value='{d['id']}' {'selected' if d['id'] == self.dataset_id else ''}>{d['name']}</option>"
            for d in self.datasets if d["records"])
        tabs = "".join(
            f"<button id='show-{key}' class='{'on' if key == self.show else ''}'>"
            f"{dot(color) + ' ' if color else ''}{label} <span class='mono'>{data['counts'][key]}</span></button>"
            for key, label, color in FILTERS)
        ds = data["dataset"]
        self.attach_html("toolbar", (
            f"<div class='picker'><select id='dataset-pick'>{options}</select>"
            f"<span class='info'>{ds['id']} · {ds['records']} records"
            f"{'' if ds.get('uploaded') else ' · showing a ' + str(data['counts']['all'] + data['counts']['excluded']) + '-row sample'}</span></div>"
            f"<div class='tabs' style='padding-top:10px'>{tabs}</div>"))
        for key, _label, _color in FILTERS:
            shell.on_click(self, f"show-{key}", lambda k=key: self.change_filter(k))
        picker = js.document.getElementById("dataset-pick")
        proxy = shell.create_proxy(lambda _e: self.change_dataset(picker.value))
        self._proxies.append(proxy)
        picker.addEventListener("change", proxy)

    def change_filter(self, key):
        self.show = key
        self.current = None
        self.show_empty_detail()
        asyncio.ensure_future(self.load_rows())

    def change_dataset(self, dataset_id):
        self.dataset_id = dataset_id
        js.window.history.replaceState(None, "", f"?dataset={dataset_id}")
        self.change_filter("all")

    def on_select(self, payload):
        row_id = payload.get("id")
        if row_id and row_id in (payload.get("ids") or []):
            self.current = int(row_id)
            asyncio.ensure_future(self.show_detail())
        else:
            self.current = None
            self.show_empty_detail()

    # ---------- detail panel
    def show_empty_detail(self):
        self.attach_html("detail", "<div class='panel'><div class='empty'>Select a record to see its fields and fix it.</div></div>")

    async def show_detail(self):
        r = await self.backend.record_async(dataset_id=self.dataset_id, n=self.current)
        if not r:
            self.show_empty_detail()
            return
        issue = r["issue"]
        bad_field = issue["field"] if issue else ""
        if issue:
            badge = f"<div class='kv'>{dot(DOT[issue['kind']])}<span>{issue['text']}</span></div>"
            explain = f"<div class='explain {issue['kind']}'>{issue['explain']}</div>"
        elif r["state"] == "valid":
            badge, explain = f"<div class='kv'>{dot(DOT['ok'])}<span>Marked as valid</span></div>", ""
        elif r["state"] == "excluded":
            badge, explain = "<div class='kv'><span class='mut'>Excluded from this dataset</span></div>", ""
        else:
            badge, explain = f"<div class='kv'>{dot(DOT['ok'])}<span>No issues</span></div>", ""
        fields = "".join(
            f"<div class='kv {'bad' if k == bad_field else ''}'><span class='m mut'>{k}</span>"
            f"<span class='grow'></span><span class='m'>{v or '—'}</span></div>" for k, v in r["fields"])
        history = "".join(
            f"<div class='kv'><span class='m mut'>{t}</span><span>{e}</span></div>" for t, e in r["history"])
        if r["state"] == "excluded":
            buttons = "<button class='btn' id='rec-restore'>Restore record</button>"
        else:
            buttons = ("<button class='btn primary' id='rec-edit'>Edit value</button>"
                       "<div class='row2'><button class='btn' id='rec-valid'>Mark as valid</button>"
                       "<button class='btn' id='rec-exclude'>Exclude record</button></div>")
        self.attach_html("detail", f"""
<div class='panel'>
  <div class='sec'>
    <div class='title'>Record {r['n']}<button class='close' id='rec-close'>✕</button></div>
    <div class='sub'>{r['fields'][0][1]} · {r['dataset']}</div>
    {badge}{explain}
  </div>
  <div class='sec'><h3>Fields <span>{len(r['fields'])} fields</span></h3>{fields}</div>
  <div class='sec'><h3>History</h3>{history}</div>
  <div class='actions'>{buttons}
    <span class='mut' style='font-size:11px'>Every change is logged in Activity.</span></div>
</div>""")
        shell.on_click(self, "rec-close", self.close_detail)
        if r["state"] == "excluded":
            shell.on_click(self, "rec-restore", lambda: asyncio.ensure_future(self.set_state("")))
        else:
            shell.on_click(self, "rec-edit", lambda: asyncio.ensure_future(self.edit_value(bad_field or "amount_billed", dict(r["fields"]))))
            shell.on_click(self, "rec-valid", lambda: asyncio.ensure_future(self.set_state("valid")))
            shell.on_click(self, "rec-exclude", lambda: asyncio.ensure_future(self.set_state("excluded")))

    def close_detail(self):
        self.table.clear_selection()
        self.current = None
        self.show_empty_detail()

    # ---------- fixes
    async def edit_value(self, field, values):
        current = str(values.get(field, "")).replace(",", "")
        new = await message.prompt(f"New value for {field}:", title=f"Edit record {self.current}", value=current)
        if new is None:
            return
        result = await self.backend.update_record_async(dataset_id=self.dataset_id, n=self.current, field=field, value=new)
        if not result["ok"]:
            message.toast(result["message"])
            return
        message.toast(f"Saved {field} for record {self.current}")
        await self.refresh()

    async def set_state(self, state):
        await self.backend.set_record_state_async(dataset_id=self.dataset_id, n=self.current, state=state)
        message.toast({"valid": "Marked as valid", "excluded": "Record excluded", "": "Record restored"}[state])
        await self.refresh()

    async def refresh(self):
        await self.load_rows()
        await self.show_detail()
