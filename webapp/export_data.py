import asyncio

import js
import widget
from wapyt import CellConfig, LayoutConfig, MainWindow, message

import shell
from dashboard_backend import DashboardData

DOT = {"Validated": "#3f7d4e", "Needs review": "#b07a1a", "Error": "#b3261e"}
ROWS = [("all", "All rows"), ("valid", "Valid only"), ("flagged", "Flagged only")]
FORMATS = [("csv", "CSV"), ("json", "JSON")]

CSS = """
.pad-left{padding:24px 0 24px 32px}.pad-detail{padding:24px 32px 24px 24px}
.ex{height:100%;display:flex;flex-direction:column}
.ex .body{flex:1;overflow:auto}
.ex .top{display:flex;align-items:center;padding:14px 20px;border-bottom:1px solid var(--wapyt-border)}
.ex .top h2{margin:0;font-size:15px;font-weight:500}.ex .top .grow{flex:1}
.ex .top select{height:28px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;font:inherit;font-size:12px}
.ex .sec{padding:14px 20px 16px;border-bottom:1px solid var(--wapyt-divider)}
.ex .sec .h{display:flex;align-items:center;gap:10px;margin-bottom:10px;font-size:13px;font-weight:500}
.ex .sec .h .n{width:20px;height:20px;display:grid;place-items:center;background:#1a1a1a;color:#fff;border-radius:2px;
  font-family:'IBM Plex Mono',monospace;font-size:11px;font-weight:400}
.ex .sec .h .hint{font-weight:400;font-size:12px;color:var(--wapyt-muted)}
.ex .sets{display:grid;grid-template-columns:1fr 1fr;column-gap:24px}
.ex label.ds{display:flex;align-items:center;gap:10px;padding:6px 0;border-bottom:1px solid var(--wapyt-divider);font-size:13px;cursor:pointer}
.ex label.ds .grow{flex:1}.ex label.ds.off{color:var(--wapyt-muted);cursor:default}
.ex .mono{font-family:'IBM Plex Mono',monospace;font-size:12px}.ex .mut{color:var(--wapyt-muted)}
.ex .opts{display:flex;gap:10px;flex-wrap:wrap}
.ex .opt{display:flex;align-items:center;gap:8px;padding:8px 14px 8px 12px;border:1px solid var(--wapyt-border);border-radius:2px;
  background:#fff;font:inherit;font-size:13px;cursor:pointer}
.ex .opt.on{border-color:#1a1a1a;background:#efeee8;font-weight:500}
.ex .opt .r{width:10px;height:10px;border-radius:50%;border:1px solid var(--wapyt-border)}
.ex .opt.on .r{border:4px solid #1a1a1a;width:6px;height:6px}
.ex .chip{display:flex;align-items:center;gap:6px;padding:5px 10px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;
  font-family:'IBM Plex Mono',monospace;font-size:12px;cursor:pointer;color:var(--wapyt-muted)}
.ex .chip.on{border-color:#1a1a1a;color:var(--wapyt-text)}
.ex .check{display:flex;align-items:center;gap:8px;font-size:12px;margin-top:10px}
.ex input[type=text]{width:100%;box-sizing:border-box;height:32px;padding:0 10px;border:1px solid var(--wapyt-border);border-radius:2px;
  font-family:'IBM Plex Mono',monospace;font-size:12px;margin-top:10px}
.ex .foot{display:flex;align-items:center;gap:12px;padding:14px 20px;border-top:1px solid var(--wapyt-border)}
.ex .foot .grow{flex:1}.ex .foot .btn{padding:0 16px}
.ex .note{font-size:11px;color:var(--wapyt-muted);margin-top:8px}
.prev{background:#efeee8;padding:6px 8px;overflow:auto}
.prev table{border-collapse:collapse;font-family:'IBM Plex Mono',monospace;font-size:11px;white-space:nowrap}
.prev th{text-align:left;color:var(--wapyt-muted);font-weight:400;padding:2px 10px 2px 0}.prev td{padding:2px 10px 2px 0}
"""


def dot(color):
    return f"<span class='dot' style='background:{color}'></span>"


class export_data(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="work", grow=1, cols=[
                CellConfig(id="builder", grow=1, css="pad-left"),
                CellConfig(id="side", width=372, css="pad-detail"),
            ]),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "export", "Export data", responsive=True)
        style = js.document.createElement("style")
        style.textContent = CSS
        js.document.head.appendChild(style)
        self.backend = DashboardData()
        self.options = None
        self.preview = None
        self.history = {"exports": [], "presets": []}
        # The export settings the page edits.
        self.s = {"dataset_ids": [], "rows": "valid", "include_excluded": False, "columns": [],
                  "mask": True, "fmt": "csv", "file_name": ""}
        self.name_edited = False
        asyncio.ensure_future(self.start())

    async def start(self):
        self.options = await self.backend.export_options_async()
        self.s["columns"] = list(self.options["columns"])
        first = next((d["id"] for d in self.options["datasets"] if d["rows"]), None)
        self.s["dataset_ids"] = [first] if first else []
        await self.refresh()

    async def refresh(self):
        """Ask the backend what this export would contain, then redraw."""
        if not self.name_edited:
            self.s["file_name"] = self.suggest_name()
        if self.s["dataset_ids"]:
            self.preview = await self.backend.export_preview_async(
                dataset_ids=self.s["dataset_ids"], rows=self.s["rows"], include_excluded=self.s["include_excluded"],
                columns=self.s["columns"], mask=self.s["mask"])
        else:
            self.preview = {"rows": 0, "counts": {"all": 0, "valid": 0, "flagged": 0}, "preview": []}
        self.history = await self.backend.export_history_async()
        self.draw()

    def suggest_name(self):
        names = {d["id"]: d["name"] for d in self.options["datasets"]}
        part = "_".join(names[i].split()[0].lower() for i in self.s["dataset_ids"][:3]) or "export"
        return f"{part}_{self.s['rows']}_2026-12-15.{self.s['fmt']}"

    # ---------- drawing
    def draw(self):
        s, p = self.s, self.preview
        sets = "".join(
            f"<label class='ds {'off' if not d['rows'] else ''}'><input type='checkbox' id='ds-{d['id']}' "
            f"{'checked' if d['id'] in s['dataset_ids'] else ''} {'disabled' if not d['rows'] else ''}>"
            f"{dot(DOT[d['status']])}<span>{d['name']}</span><span class='grow'></span>"
            f"<span class='mono mut'>{d['rows']:,}{'' if d['uploaded'] or not d['rows'] else ' sample'}</span></label>"
            for d in self.options["datasets"])
        rows = "".join(
            f"<button class='opt {'on' if s['rows'] == k else ''}' id='rows-{k}'><span class='r'></span>{l}"
            f"<span class='mono mut'>{p['counts'][k]:,}</span></button>" for k, l in ROWS)
        cols = "".join(
            f"<button class='chip {'on' if c in s['columns'] else ''}' id='col-{c}'>{'✓' if c in s['columns'] else '+'} {c}</button>"
            for c in self.options["columns"])
        fmts = "".join(f"<button class='opt {'on' if s['fmt'] == k else ''}' id='fmt-{k}'><span class='r'></span>{l}</button>"
                       for k, l in FORMATS)
        presets = "".join(f"<option value='{i}'>{p_['name']}</option>" for i, p_ in enumerate(self.history["presets"]))
        file_name = s["file_name"].replace("'", "")
        self.attach_html("builder", f"""
<div class='panel ex'>
  <div class='top'><h2>New export</h2><span class='grow'></span>
    <select id='preset'><option value=''>Load saved preset</option>{presets}</select></div>
  <div class='body'>
    <div class='sec'><div class='h'><span class='n'>1</span>Choose datasets
      <span class='hint'>{len(s['dataset_ids'])} selected</span></div><div class='sets'>{sets}</div>
      <div class='note'>Built-in demo datasets export their 120-row sample. Datasets you import export in full.</div></div>
    <div class='sec'><div class='h'><span class='n'>2</span>Which rows</div><div class='opts'>{rows}</div>
      <label class='check'><input type='checkbox' id='excluded' {'checked' if s['include_excluded'] else ''}>
        Include excluded records</label></div>
    <div class='sec'><div class='h'><span class='n'>3</span>Columns<span class='hint'>{len(s['columns'])} of {len(self.options['columns'])}</span></div>
      <div class='opts'>{cols}</div>
      <label class='check'><input type='checkbox' id='mask' {'checked' if s['mask'] else ''}>
        Mask patient_id (PT-***91) <span class='mut'>recommended when sharing outside the team</span></label></div>
    <div class='sec'><div class='h'><span class='n'>4</span>Format &amp; file name</div><div class='opts'>{fmts}</div>
      <input type='text' id='file-name' value='{file_name}'></div>
  </div>
  <div class='foot'><span class='mono mut'>{p['rows']:,} rows · {len(s['columns'])} columns</span><span class='grow'></span>
    <button class='btn' id='save-preset'>Save as preset</button>
    <button class='btn primary' id='export'>Export {p['rows']:,} rows</button></div>
</div>""")
        self.draw_side()
        self.wire()

    def draw_side(self):
        p = self.preview
        if p["preview"]:
            head = "".join(f"<th>{k}</th>" for k in p["preview"][0])
            body = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row.values()) + "</tr>" for row in p["preview"])
            preview = f"<div class='prev'><table><tr>{head}</tr>{body}</table></div>"
        else:
            preview = "<span class='mut'>Nothing to export with these settings.</span>"
        history = "".join(
            f"<div class='kv'><div><div class='m'>{e['file']}</div><div class='mut' style='font-size:11px'>"
            f"{e['rows']:,} rows · {e['format']} · {e['time']}</div></div><span class='grow'></span>"
            f"<button class='linkbtn' id='again-{i}'>Download again</button></div>"
            for i, e in enumerate(self.history["exports"]))
        self.attach_html("side", f"""
<div class='panel'>
  <div class='sec'><h3>Preview <span>first {len(p['preview'])} rows</span></h3>{preview}</div>
  <div class='sec'><h3>Export history</h3>{history or "<span class='mut' style='font-size:12px'>No exports yet.</span>"}</div>
</div>""")
        for i, e in enumerate(self.history["exports"]):
            shell.on_click(self, f"again-{i}", lambda e=e: asyncio.ensure_future(self.run_export(e["settings"])))

    # ---------- controls
    def wire(self):
        for d in self.options["datasets"]:
            if d["rows"]:
                shell.on_click(self, f"ds-{d['id']}", lambda i=d["id"]: self.toggle_dataset(i))
        for k, _l in ROWS:
            shell.on_click(self, f"rows-{k}", lambda k=k: self.update(rows=k))
        for c in self.options["columns"]:
            shell.on_click(self, f"col-{c}", lambda c=c: self.toggle_column(c))
        for k, _l in FORMATS:
            shell.on_click(self, f"fmt-{k}", lambda k=k: self.update(fmt=k))
        shell.on_click(self, "excluded", lambda: self.update(include_excluded=not self.s["include_excluded"]))
        shell.on_click(self, "mask", lambda: self.update(mask=not self.s["mask"]))
        shell.on_click(self, "export", lambda: asyncio.ensure_future(self.run_export(dict(self.s))))
        shell.on_click(self, "save-preset", lambda: asyncio.ensure_future(self.save_preset()))
        self.watch("file-name", "input", self.rename)
        self.watch("preset", "change", self.load_preset)

    def watch(self, element_id, event, handler):
        element = js.document.getElementById(element_id)

        def fired(_event):
            handler(element.value)

        proxy = shell.create_proxy(fired)
        self._proxies.append(proxy)
        element.addEventListener(event, proxy)

    def update(self, **changes):
        self.s.update(changes)
        asyncio.ensure_future(self.refresh())

    def toggle_dataset(self, dataset_id):
        ids = self.s["dataset_ids"]
        self.update(dataset_ids=[i for i in ids if i != dataset_id] if dataset_id in ids else ids + [dataset_id])

    def toggle_column(self, column):
        cols = self.s["columns"]
        if column in cols and len(cols) == 1:
            message.toast("Keep at least one column.", kind="warning")
            return
        order = self.options["columns"]
        chosen = [c for c in cols if c != column] if column in cols else cols + [column]
        self.update(columns=[c for c in order if c in chosen])

    def rename(self, value):
        self.s["file_name"] = value
        self.name_edited = True

    def load_preset(self, index):
        if index == "":
            return
        self.s.update(self.history["presets"][int(index)]["settings"])
        self.name_edited = True
        asyncio.ensure_future(self.refresh())

    async def save_preset(self):
        name = await message.prompt("Name this preset:", title="Save export preset", value="")
        if not name:
            return
        result = await self.backend.save_preset_async(name=name, settings=dict(self.s))
        message.toast("Preset saved" if result["ok"] else result["message"], kind="success" if result["ok"] else "warning")
        await self.refresh()

    async def run_export(self, settings):
        if not settings["dataset_ids"]:
            message.toast("Choose at least one dataset.", kind="warning")
            return
        name = settings["file_name"].strip() or self.suggest_name()
        if not name.lower().endswith("." + settings["fmt"]):
            name = name.rsplit(".", 1)[0] + "." + settings["fmt"]
        result = await self.backend.export_data_async(
            dataset_ids=settings["dataset_ids"], rows=settings["rows"], include_excluded=settings["include_excluded"],
            columns=settings["columns"], mask=settings["mask"], fmt=settings["fmt"], file_name=name)
        if not result["ok"]:
            message.toast(result["message"], kind="warning")
            return
        kind = "application/json" if settings["fmt"] == "json" else "text/csv"
        blob = js.Blob.new([result["content"]], js.Object.fromEntries([["type", kind]]))
        link = js.document.createElement("a")
        link.href = js.URL.createObjectURL(blob)
        link.download = result["file_name"]
        link.click()
        message.toast(f"Exported {result['rows']:,} rows to {result['file_name']}", kind="success")
        await self.refresh()
