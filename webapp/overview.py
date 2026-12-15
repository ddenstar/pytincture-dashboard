import asyncio

import js
import widget
from pyodide.ffi import create_proxy
from wapyt import (CellConfig, ColumnConfig, DataTableConfig, FieldConfig, Form, FormConfig,
                   LayoutConfig, MainWindow, ModalConfig, ModalWindow, TableAction, message)

import shell
from dashboard_backend import DashboardData

def metric(label, value, detail, dot=""):
    marker = f"<span class='dot {dot}'></span>" if dot else ""
    return (
        "<div class='metric'>"
        f"<div class='label'>{marker}{label}</div>"
        f"<div class='value'>{value}</div>"
        f"<div class='detail'>{detail}</div>"
        "</div>"
    )


def quality_html(q):
    bar = "".join(f"<div class='q{i}' style='flex:{p['count']}'></div>" for i, p in enumerate(q["parts"]))
    rows = "".join(
        f"<div class='qrow'><span><span class='sw q{i}'></span>{p['label']}</span>"
        f"<span class='num'>{p['count']:,}</span><span class='num'>{p['share']}%</span></div>"
        for i, p in enumerate(q["parts"]))
    return (f"<div><div class='panel-head'><h2>Data quality</h2>"
            f"<span>{q['processed']} processed datasets</span></div>"
            f"<div class='bar'>{bar}</div>{rows}<div class='note'>{q['note']}</div></div>")


def activity_html(items):
    rows = "".join(
        f"<div class='arow'><span class='t'>{a['time']}</span><span class='e'>{a['event']}</span>"
        f"<span class='d'>{a['dataset']}</span><span class='num'>{a['result']}</span></div>"
        for a in items)
    return (f"<div><div class='panel-head'><h2>Recent activity</h2>"
            f"<span><a href='#' style='color:inherit'>View all activity</a></span></div>{rows}</div>")




STATUS_DOT = {"Validated": "ok", "Needs review": "warn", "Error": "err"}


def cards_html(rows):
    """Phone screens show each dataset as a card instead of a table row."""
    cards = []
    for r in rows:
        action = "View error" if r["status"] == "Error" else "Validate"
        flagged = str(r.get("flagged") or "")
        if flagged.endswith("%"):
            flagged += " flagged"
        cards.append(
            "<div class='card'>"
            f"<div class='l1'><b>{r['name']}</b><span class='n'>{r['records']}</span></div>"
            f"<div class='m'>{r['id']} · {r['source']}</div>"
            f"<div class='st'><span class='dot {STATUS_DOT.get(r['status'], '')}'></span> {r['status']}"
            f"<span class='m'>{flagged}</span></div>"
            f"<div class='l4'><span class='m'>Updated {str(r.get('updated', ''))[5:]}</span>"
            f"<a href='/datasets/'>Open</a><a href='/datasets/'>{action}</a></div>"
            "</div>")
    if not cards:
        cards.append("<div class='empty'>No datasets match.</div>")
    return "".join(cards)


class overview(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="metrics", height=104),
            CellConfig(id="tabs", height=56, css="pad"),
            CellConfig(id="table", grow=1, css="pad"),
            CellConfig(id="cards", css="pad"),
            CellConfig(id="bottom", height=330, css="pad"),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "overview", "Overview", show_import=True, responsive=True)

        self.backend = DashboardData()
        self.all_rows = []
        self.attach_html("tabs", (
            "<div class='tabs'><h2>Datasets</h2>"
            "<button id='tab-all' class='on'>All</button>"
            "<button id='tab-validated'>Validated</button>"
            "<button id='tab-review'>Needs review</button>"
            "<button id='tab-error'>Error</button></div>"
        ))
        self.table = self.add_datatable("table", DataTableConfig(
            columns=[
                ColumnConfig(id="name", header="Dataset"),
                ColumnConfig(id="id", header="ID", width=90, css="mono"),
                ColumnConfig(id="source", header="Source", css="mono"),
                ColumnConfig(id="records", header="Records", align="right", sort_by="records_num", width=110),
                ColumnConfig(id="status", header="Validation status", cell_class_by="status_class", width=170),
                ColumnConfig(id="flagged", header="Flagged", width=150, css="mono"),
                ColumnConfig(id="updated", header="Last updated", css="mono", width=160),
            ],
            rows=[],
            selection="multi",
            filterable=True,
            filter_placeholder="Filter datasets",
            resizable_columns=True,
            sort_by="updated",
            sort_dir="desc",
            context_actions=[TableAction("open", "Open", "mdi-open-in-new"),
                             TableAction("validate", "Validate", "mdi-check-decagram-outline")],
        ))
        self.table.on_action(lambda p: shell.go_to("datasets"))
        self.attach_html("cards", "<div class='cards'><input id='card-filter' placeholder='Filter datasets'>"
                                  "<div id='card-list'></div></div>")
        self.card_rows = []

        def filter_cards(_e=None):
            self.render_cards()

        proxy = create_proxy(filter_cards)
        self._proxies.append(proxy)
        js.document.getElementById("card-filter").addEventListener("input", proxy)

        for tab, status in [("all", None), ("validated", "Validated"),
                            ("review", "Needs review"), ("error", "Error")]:
            proxy = create_proxy(lambda _e, t=tab, s=status: self.show_tab(t, s))
            self._proxies.append(proxy)
            js.document.getElementById(f"tab-{tab}").addEventListener("click", proxy)

        self.build_import_popup()
        asyncio.ensure_future(self.load_data())

    def build_import_popup(self):
        self.modal = ModalWindow(ModalConfig(title="Import dataset", width=440, height=380))
        self.import_form = Form(FormConfig(
            fields=[
                FieldConfig(id="name", label="Dataset name", type="text", required=True,
                            placeholder="e.g. Lab Results"),
                FieldConfig(id="source", label="Source file", type="text", required=True,
                            placeholder="e.g. lab_results_dec.csv"),
                FieldConfig(id="records", label="Number of records", type="number", required=True, min=0),
            ],
            submit_text="Import",
            cancel_text="Cancel",
        ), container=self.modal.body)
        self.import_form.on_submit(lambda values: asyncio.ensure_future(self.do_import(values)))
        self.import_form.on_cancel(lambda _v: self.modal.hide())

        shell.on_click(self, "import-btn", self.open_import)
        shell.on_click(self, "m-import-btn", self.open_import)

    def open_import(self):
        self.import_form.clear()
        self.modal.show()

    async def do_import(self, values):
        self.import_form.set_busy(True)
        result = await self.backend.import_dataset_async(
            name=values["name"], source=values["source"], records=int(values["records"]))
        self.import_form.set_busy(False)
        if not result["ok"]:
            message.toast(result["message"])
            return
        self.modal.hide()
        message.toast(f"Imported {values['name']} as {result['id']}")
        self.show_tab("all", None)
        await self.load_data()

    def show_tab(self, tab, status):
        for name in ("all", "validated", "review", "error"):
            js.document.getElementById(f"tab-{name}").classList.toggle("on", name == tab)
        rows = self.all_rows if status is None else [r for r in self.all_rows if r["status"] == status]
        self.table.set_rows(rows)
        self.card_rows = rows
        self.render_cards()

    def render_cards(self):
        text = js.document.getElementById("card-filter").value.strip().lower()
        rows = [r for r in self.card_rows if not text or text in f"{r['name']} {r['id']} {r['source']}".lower()]
        js.document.getElementById("card-list").innerHTML = cards_html(rows)

    def update_tab_counts(self):
        counts = {"all": len(self.all_rows)}
        for name, status in [("validated", "Validated"), ("review", "Needs review"), ("error", "Error")]:
            counts[name] = sum(1 for r in self.all_rows if r["status"] == status)
        labels = {"all": "All", "validated": "Validated", "review": "Needs review", "error": "Error"}
        for name, label in labels.items():
            js.document.getElementById(f"tab-{name}").textContent = f"{label} {counts[name]}"

    async def load_data(self):
        self.all_rows = await self.backend.datasets_async()
        self.table.set_rows(self.all_rows)
        self.card_rows = self.all_rows
        self.render_cards()
        self.update_tab_counts()

        m = await self.backend.metrics_async()
        share = m["valid_records"] / m["records"] * 100
        self.attach_html("metrics", (
            "<div class='metrics'>"
            + metric("Total datasets", m["datasets"],
                     f"{m['validated_sets']} validated, {m['review_sets']} to review, {m['error_sets']} error")
            + metric("Total records", f"{m['records']:,}", f"Across {m['processed']} processed datasets")
            + metric("Validated records", f"{m['valid_records']:,}", f"{share:.1f}% of all records", "ok")
            + metric("Records requiring review", f"{m['flagged_records']:,}",
                     "Missing, duplicate or flagged. <a href='#'>Review</a>", "warn")
            + "</div>"
        ))

        q = await self.backend.quality_async()
        a = await self.backend.activity_async()
        self.attach_html("bottom", f"<div class='bottom'>{quality_html(q)}{activity_html(a)}</div>")
