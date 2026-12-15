import asyncio

import js
import widget
from wapyt import CellConfig, LayoutConfig, MainWindow, message

import shell
from dashboard_backend import DashboardData

STEPS = ["Upload file", "Match columns", "Validate", "Review & import"]
DOT = {"ok": "#3f7d4e", "warn": "#b07a1a", "skip": "#8c8b85", "dup": "#8c8b85", "err": "#b3261e", "valid": "#3f7d4e"}


def dot(kind):
    return f"<span class='dot' style='background:{DOT[kind]}'></span>"


class import_data(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="work", grow=1, cols=[
                CellConfig(id="wizard", grow=1, css="pad-left"),
                CellConfig(id="side", width=372, css="pad-detail"),
            ]),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "import", "Import data", responsive=True)
        style = js.document.createElement("style")
        style.textContent = """
.pad-left{padding:24px 0 24px 32px}.pad-detail{padding:24px 32px 24px 24px}
.wiz{height:100%;display:flex;flex-direction:column}
.wiz .body{flex:1;overflow:auto}
.steps{display:flex;align-items:center;gap:12px;padding:16px 20px;border-bottom:1px solid var(--wapyt-border)}
.steps .s{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--wapyt-muted);white-space:nowrap}
.steps .s.on{color:var(--wapyt-text);font-weight:500}.steps .s.done{color:var(--wapyt-text)}
.steps .n{width:22px;height:22px;display:grid;place-items:center;border:1px solid var(--wapyt-border);border-radius:2px;
  font-family:'IBM Plex Mono',monospace;font-size:11px}
.steps .on .n,.steps .done .n{background:#1a1a1a;border-color:#1a1a1a;color:#fff}
.steps .line{flex:1;height:1px;background:var(--wapyt-border)}.steps .line.done{background:#1a1a1a}
.drop{margin:32px 20px;border:1px dashed var(--wapyt-text);padding:48px 20px;text-align:center;cursor:pointer}
.drop b{display:block;font-size:15px;font-weight:500;margin-bottom:6px}.drop span{color:var(--wapyt-muted);font-size:12px}
.file{display:flex;align-items:center;gap:12px;padding:14px 20px;border-bottom:1px solid var(--wapyt-divider)}
.file .badge{width:40px;height:40px;border:1px solid #1a1a1a;display:grid;place-items:center;font-family:'IBM Plex Mono',monospace;font-size:11px}
.file .fn{font-family:'IBM Plex Mono',monospace;font-size:13px}.file .meta{font-size:12px;color:var(--wapyt-muted)}
.intro{padding:16px 20px 8px}.intro h2{margin:0 0 6px;font-size:15px;font-weight:500}
.intro .sum{display:flex;gap:16px;font-size:12px;color:var(--wapyt-muted)}
.map{width:calc(100% - 28px);margin:0 14px;border-collapse:collapse;font-size:13px}
.map th{text-align:left;font-weight:500;font-size:12px;color:var(--wapyt-muted);padding:8px 6px;border-bottom:1px solid var(--wapyt-border)}
.map td{padding:6px;border-bottom:1px solid var(--wapyt-divider);vertical-align:middle}
.map tr.warn td{background:#faf1de}.map tr.skip td.src{color:var(--wapyt-muted)}
.map .m{font-family:'IBM Plex Mono',monospace;font-size:12px}.map .mut{color:var(--wapyt-muted)}
.map select{height:28px;width:170px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;
  font-family:'IBM Plex Mono',monospace;font-size:12px}
.map .note{display:block;font-family:'IBM Plex Mono',monospace;font-size:10px;color:var(--wapyt-muted)}
.foot{display:flex;align-items:center;gap:12px;padding:14px 20px;border-top:1px solid var(--wapyt-border)}
.foot .grow{flex:1}.foot .btn{padding:0 16px}
.result{display:grid;grid-template-columns:repeat(4,1fr);margin:8px 20px;border-top:1px solid var(--wapyt-border)}
.result div{padding:14px 16px 14px 0}.result .l{font-size:12px;color:var(--wapyt-muted);display:flex;gap:6px;align-items:center}
.result .v{font-size:24px;margin-top:4px}
.msg{margin:12px 20px;padding:10px 12px;background:#efeee8;font-size:12px}.msg.err{background:#fae8e3}
.field{display:grid;gap:4px;margin-bottom:12px}.field label{font-size:12px;color:var(--wapyt-muted)}
.field input,.field select{height:32px;padding:0 10px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;font:inherit;font-size:13px}
.field input[readonly]{background:#efeee8;color:var(--wapyt-muted)}
"""
        js.document.head.appendChild(style)
        self.backend = DashboardData()
        self.reset()
        asyncio.ensure_future(self.draw_side())

    # ---------- state
    def reset(self):
        self.step = 0
        self.text = ""
        self.info = None      # what analyze_csv found
        self.mapping = {}     # column in file -> field ("" = don't import)
        self.check = None     # what validate_csv found
        self.name = ""
        self.draw()

    # ---------- drawing
    def stepper(self):
        parts = []
        for i, label in enumerate(STEPS):
            cls = "done" if i < self.step else ("on" if i == self.step else "")
            mark = "✓" if i < self.step else str(i + 1)
            parts.append(f"<div class='s {cls}'><span class='n'>{mark}</span>{label}</div>")
            if i < len(STEPS) - 1:
                parts.append(f"<div class='line {'done' if i < self.step else ''}'></div>")
        return f"<div class='steps'>{''.join(parts)}</div>"

    def file_bar(self):
        i = self.info
        return (f"<div class='file'><div class='badge'>CSV</div><div><div class='fn'>{i['file_name']}</div>"
                f"<div class='meta'>{i['rows']:,} rows · {len(i['columns'])} columns · {i['size']}</div></div>"
                f"<span style='flex:1'></span><button class='linkbtn' id='replace'>Replace file</button></div>")

    def draw(self):
        body, foot = [self.step_upload, self.step_match, self.step_validate, self.step_review][self.step]()
        self.attach_html("wizard", f"<div class='panel wiz'>{self.stepper()}<div class='body'>{body}</div>{foot}</div>")
        self.wire()

    def step_upload(self):
        body = ("<div class='drop' id='drop'><b>Choose a CSV file to import</b>"
                "<span>Click here to pick a file from your computer. The first row should hold the column names.</span>"
                "<input type='file' id='file' accept='.csv,text/csv' style='display:none'></div>")
        return body, ""

    def step_match(self):
        kinds = [c["kind"] for c in self.info["columns"]]
        options = lambda chosen: "".join(
            f"<option value='{f}' {'selected' if f == chosen else ''}>{f}</option>" for f in self.info["fields"]
        ) + f"<option value='' {'selected' if not chosen else ''}>Don't import</option>"
        rows = "".join(
            f"<tr class='{c['kind']}'><td class='m src'>{c['column']}</td><td class='m mut'>{c['sample'][:22]}</td>"
            f"<td class='mut'>→</td><td><select id='map-{i}'>{options(self.mapping[c['column']])}</select></td>"
            f"<td>{dot(c['kind'])} {'Matched' if c['kind'] == 'ok' else ('Check format' if c['kind'] == 'warn' else 'Skipped')}"
            f"<span class='note'>{c['note']}</span></td></tr>"
            for i, c in enumerate(self.info["columns"]))
        body = (self.file_bar() + "<div class='intro'><h2>Match columns</h2><div class='sum'>"
                f"<span>{dot('ok')} {kinds.count('ok')} matched</span><span>{dot('warn')} {kinds.count('warn')} need a check</span>"
                f"<span>{dot('skip')} {kinds.count('skip')} skipped</span></div></div>"
                "<table class='map'><tr><th>Column in your file</th><th>Sample value</th><th></th><th>Maps to field</th>"
                f"<th>Status</th></tr>{rows}</table>")
        foot = ("<div class='foot'><button class='btn' id='back'>Back</button><span class='grow'></span>"
                "<button class='btn primary' id='next'>Continue to validation</button></div>")
        return body, foot

    def step_validate(self):
        c = self.check["counts"]
        missing = self.check["missing_fields"]
        warning = (f"<div class='msg err'>No column is mapped to {', '.join(missing)}. Go back and match one, "
                   "or rows will be flagged.</div>") if missing else ""
        body = (self.file_bar() + "<div class='intro'><h2>Validate</h2><div class='sum'>"
                f"<span>Every row was checked. {self.check['fixed']:,} values had their format fixed automatically.</span></div></div>"
                "<div class='result'>"
                f"<div><div class='l'>{dot('valid')}Valid</div><div class='v'>{c['valid']:,}</div></div>"
                f"<div><div class='l'>{dot('warn')}Missing values</div><div class='v'>{c['warn']:,}</div></div>"
                f"<div><div class='l'>{dot('dup')}Duplicates</div><div class='v'>{c['dup']:,}</div></div>"
                f"<div><div class='l'>{dot('err')}Out of range</div><div class='v'>{c['err']:,}</div></div></div>"
                f"{warning}<div class='msg'>Rows with problems are still imported and flagged, so you can fix them on the Records page.</div>")
        foot = ("<div class='foot'><button class='btn' id='back'>Back</button><span class='grow'></span>"
                "<button class='btn primary' id='next'>Continue to review</button></div>")
        return body, foot

    def step_review(self):
        c = self.check["counts"]
        flagged = self.check["rows"] - c["valid"]
        mapped = "".join(f"<tr><td class='m'>{col}</td><td class='mut'>→</td><td class='m'>{f}</td></tr>"
                         for col, f in self.mapping.items() if f)
        body = (self.file_bar() + "<div class='intro'><h2>Review & import</h2><div class='sum'>"
                f"<span>{self.check['rows']:,} rows will be imported as “{self.name or '—'}”, "
                f"{flagged:,} of them flagged for review.</span></div></div>"
                f"<table class='map'><tr><th>Column</th><th></th><th>Field</th></tr>{mapped}</table>")
        foot = ("<div class='foot'><button class='btn' id='back'>Back</button><span class='grow'></span>"
                "<button class='btn primary' id='next'>Import dataset</button></div>")
        return body, foot

    async def draw_side(self):
        recent = await self.backend.recent_imports_async()
        rows = "".join(
            f"<div class='kv'>{dot('err' if a['event'] == 'Import failed' else 'ok')}<span>{a['dataset']}</span>"
            f"<span class='grow'></span><span class='m mut'>{a['time']}</span></div>" for a in recent)
        name = self.name.replace("'", "&#39;")
        self.attach_html("side", f"""
<div class='panel'>
  <div class='sec'><h3>Import settings</h3>
    <div class='field'><label>Dataset name</label><input id='ds-name' value='{name}' placeholder='Name this dataset'></div>
    <div class='field'><label>Dataset ID</label><input readonly value='Assigned automatically'></div>
  </div>
  <div class='sec'>
    <div class='field'><label>Delimiter</label><select disabled><option>Comma ( , )</option></select></div>
    <div class='field'><label>Header row</label><select disabled><option>Row 1</option></select></div>
    <div class='field'><label>If duplicate rows are found</label><select disabled><option>Flag them for review</option></select></div>
  </div>
  <div class='sec'><h3>Recent imports</h3>{rows or "<span class='mut'>None yet.</span>"}</div>
</div>""")
        box = js.document.getElementById("ds-name")
        proxy = shell.create_proxy(lambda _e: self.set_name(box.value))
        self._proxies.append(proxy)
        box.addEventListener("input", proxy)

    def set_name(self, value):
        self.name = value
        if self.step == 3:   # keep the review summary in step with the name
            self.draw()

    # ---------- buttons
    def wire(self):
        if self.step == 0:
            shell.on_click(self, "drop", lambda: js.document.getElementById("file").click())
            picker = js.document.getElementById("file")
            proxy = shell.create_proxy(lambda _e: asyncio.ensure_future(self.read_file(picker.files.item(0))))
            self._proxies.append(proxy)
            picker.addEventListener("change", proxy)
            return
        shell.on_click(self, "replace", self.reset)
        shell.on_click(self, "back", self.go_back)
        shell.on_click(self, "next", lambda: asyncio.ensure_future(self.go_next()))
        if self.step == 1:
            for i, c in enumerate(self.info["columns"]):
                self.watch_select(f"map-{i}", c["column"])

    def watch_select(self, element_id, column):
        """Re-check a column whenever its dropdown changes."""
        select = js.document.getElementById(element_id)

        def changed(_event):
            asyncio.ensure_future(self.remap(column, select.value))

        proxy = shell.create_proxy(changed)
        self._proxies.append(proxy)
        select.addEventListener("change", proxy)

    async def read_file(self, file):
        if file is None:
            return
        self.text = await file.text()
        info = await self.backend.analyze_csv_async(file_name=file.name, text=self.text)
        if not info["ok"]:
            message.toast(info["message"], kind="error")
            return
        self.info = info
        self.mapping = {c["column"]: c["field"] for c in info["columns"]}
        self.name = info["suggested_name"]
        self.step = 1
        self.draw()
        await self.draw_side()

    async def remap(self, column, field):
        self.mapping[column] = field
        col = next(c for c in self.info["columns"] if c["column"] == column)
        status = await self.backend.column_status_async(field=field, samples=[col["sample"]])
        col.update(field=field, kind=status["kind"], note=status["note"])
        self.draw()

    def go_back(self):
        self.step -= 1
        self.draw()

    async def go_next(self):
        if self.step == 1:
            chosen = [f for f in self.mapping.values() if f]
            if len(chosen) != len(set(chosen)):
                message.toast("Each field can only be matched to one column.", kind="warning")
                return
            self.check = await self.backend.validate_csv_async(text=self.text, mapping=self.mapping)
        elif self.step == 3:
            await self.do_import()
            return
        self.step += 1
        self.draw()

    async def do_import(self):
        if not self.name.strip():
            message.toast("Give the dataset a name in Import settings.", kind="warning")
            return
        result = await self.backend.import_csv_async(name=self.name, file_name=self.info["file_name"],
                                                     text=self.text, mapping=self.mapping)
        if not result["ok"]:
            message.toast(result["message"])
            return
        go = await message.confirm(
            f"Imported {result['rows']:,} rows as {result['id']}. {result['flagged']:,} rows are flagged for review.",
            title="Import complete", ok_text="Open records", cancel_text="Import another file")
        if go:
            shell.go_to("records", f"?dataset={result['id']}")
        else:
            self.reset()
            await self.draw_side()
