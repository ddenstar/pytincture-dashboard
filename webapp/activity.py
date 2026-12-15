import asyncio

import js
import widget
from wapyt import CellConfig, LayoutConfig, MainWindow, message

import shell
from dashboard_backend import DashboardData

TABS = [("all", "All"), ("import", "Imports"), ("valid", "Validations"), ("fix", "Record fixes"),
        ("export", "Exports"), ("delete", "Deletions")]
RANGES = [(7, "Last 7 days"), (30, "Last 30 days"), (0, "All time")]
COLOR = {"import": "#1a1a1a", "fail": "#b3261e", "valid": "#3f7d4e", "flag": "#b07a1a", "fix": "#33528c",
         "export": "#8c8b85", "delete": "#b3261e"}

CSS = """
.pad-left{padding:24px 0 24px 32px}.pad-detail{padding:24px 32px 24px 24px}
.log{height:100%;display:flex;flex-direction:column}
.log .tools{display:flex;align-items:center;gap:16px;padding:12px 16px;border-bottom:1px solid var(--wapyt-border)}
.log .tools .grow{flex:1}
.log .tools .tabs{gap:12px}.log .tools .tabs button{white-space:nowrap}
.log .tools select,.log .tools input{height:28px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;font:inherit;font-size:12px;padding:0 8px}
.log .tools input{width:120px}
.log .list{flex:1;overflow:auto}
.log .day{padding:12px 16px 6px;font-size:12px;font-weight:500;color:var(--wapyt-muted)}
.log .ev{display:grid;grid-template-columns:44px 8px 1fr 170px 60px;gap:14px;align-items:center;padding:10px 16px;
  border-bottom:1px solid var(--wapyt-divider);cursor:pointer;border-left:2px solid transparent}
.log .ev:hover{background:#f6f5f0}.log .ev.sel{background:#efeee8;border-left-color:#1a1a1a}
.log .ev .t{font-family:'IBM Plex Mono',monospace;font-size:12px;color:var(--wapyt-muted)}
.log .ev .what b{display:block;font-weight:500;font-size:13px}.log .ev .what span{font-size:12px;color:var(--wapyt-muted)}
.log .ev .ds{font-size:12px}.log .ev .who{font-size:12px;color:var(--wapyt-muted);text-align:right}
.log .ev.undone .what b{text-decoration:line-through;color:var(--wapyt-muted)}
.log .foot{padding:12px 16px;font-size:12px;color:var(--wapyt-muted);border-top:1px solid var(--wapyt-divider)}
.log .empty{padding:40px 16px;text-align:center;color:var(--wapyt-muted);font-size:13px}
.diff div{display:flex;justify-content:space-between;padding:6px 10px;font-family:'IBM Plex Mono',monospace;font-size:12px}
.diff .b{background:#fae8e3;color:#b3261e}.diff .a{background:#e8f2e8;color:#3f7d4e}
"""


def dot(color):
    return f"<span class='dot' style='background:{color}'></span>"


class activity(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="work", grow=1, cols=[
                CellConfig(id="list", grow=1, css="pad-left"),
                CellConfig(id="detail", width=372, css="pad-detail"),
            ]),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "activity", "Activity", responsive=True)
        style = js.document.createElement("style")
        style.textContent = CSS
        js.document.head.appendChild(style)
        self.backend = DashboardData()
        self.kind, self.days, self.search = "all", 30, ""
        self.selected = None
        self.data = None
        self.show_empty()
        asyncio.ensure_future(self.load())

    async def load(self):
        self.data = await self.backend.activity_log_async(kind=self.kind, search=self.search, days=self.days)
        self.draw()

    # ---------- the log
    def draw(self):
        d = self.data
        tabs = "".join(
            f"<button id='tab-{k}' class='{'on' if k == self.kind else ''}'>{l} <span class='mono'>{d['counts'][k]}</span></button>"
            for k, l in TABS)
        ranges = "".join(f"<option value='{n}' {'selected' if n == self.days else ''}>{l}</option>" for n, l in RANGES)
        groups = ""
        for g in d["groups"]:
            rows = "".join(
                f"<div class='ev {'sel' if e['id'] == self.selected else ''} {'undone' if e['undone'] else ''}' id='ev-{e['id']}'>"
                f"<span class='t'>{e['time'][6:]}</span>{dot(COLOR[e['kind']])}"
                f"<div class='what'><b>{e['event']}</b><span>{e['result']}</span></div>"
                f"<span class='ds'>{e['dataset']}</span><span class='who'>{e['who']}</span></div>" for e in g["events"])
            groups += f"<div class='day'>{g['label']}</div>{rows}"
        search = self.search.replace("'", "")
        self.attach_html("list", f"""
<div class='panel log'>
  <div class='tools'><div class='tabs' style='padding:0'>{tabs}</div><span class='grow'></span>
    <select id='range'>{ranges}</select><input id='search' placeholder='Search activity' value='{search}'></div>
  <div class='list'>{groups or "<div class='empty'>No activity matches.</div>"}</div>
  <div class='foot'>Showing {d['shown']} event{'s' if d['shown'] != 1 else ''}</div>
</div>""")
        for k, _l in TABS:
            shell.on_click(self, f"tab-{k}", lambda k=k: self.set_filter(kind=k))
        for g in d["groups"]:
            for e in g["events"]:
                shell.on_click(self, f"ev-{e['id']}", lambda i=e["id"]: asyncio.ensure_future(self.select(i)))
        self.watch("range", "change", lambda v: self.set_filter(days=int(v)))
        self.watch("search", "change", lambda v: self.set_filter(search=v))

    def watch(self, element_id, event, handler):
        element = js.document.getElementById(element_id)

        def fired(_event):
            handler(element.value)

        proxy = shell.create_proxy(fired)
        self._proxies.append(proxy)
        element.addEventListener(event, proxy)

    def set_filter(self, **changes):
        self.kind = changes.get("kind", self.kind)
        self.days = changes.get("days", self.days)
        self.search = changes.get("search", self.search)
        asyncio.ensure_future(self.load())

    # ---------- the detail panel
    def show_empty(self):
        self.attach_html("detail", "<div class='panel'><div class='empty'>Select an event to see what changed.</div></div>")

    async def select(self, activity_id):
        self.selected = activity_id
        self.draw()
        e = await self.backend.activity_detail_async(activity_id=activity_id)
        if not e:
            self.show_empty()
            return
        change = ""
        if e["change"]:
            c = e["change"]
            change = (f"<div class='sec'><h3>Change</h3><div class='diff'>"
                      f"<div class='b'><span>− {c['field']}</span><span>{c['before']}</span></div>"
                      f"<div class='a'><span>+ {c['field']}</span><span>{c['after']}</span></div></div>"
                      f"{'<p class=mut style=font-size:12px>This change was undone.</p>' if e['undone'] else ''}</div>")
        where = "".join(f"<div class='kv'><span class='mut'>{k}</span><span class='grow'></span><span class='m'>{v}</span></div>"
                        for k, v in e["where"])
        labels = dict(TABS)
        week = "".join(f"<div class='kv'>{dot(COLOR[k])}<span>{labels[k]}</span><span class='grow'></span><span class='m'>{n}</span></div>"
                       for k, n in e["week"].items())
        buttons = ""
        if e["open"]:
            buttons += "<button class='btn primary' id='open'>Open in Records</button>"
        if e["undoable"]:
            buttons += "<button class='btn' id='undo'>Undo this change</button>"
        self.attach_html("detail", f"""
<div class='panel'>
  <div class='sec'><div class='title'>{e['event']}<button class='close' id='close'>✕</button></div>
    <div class='sub'>{e['when']} · by {e['who']}</div><div style='font-size:12px'>{e['result']}</div></div>
  {change}
  <div class='sec'><h3>Where</h3>{where}</div>
  <div class='sec'><h3>This week</h3>{week}</div>
  {f"<div class='actions'>{buttons}</div>" if buttons else ""}
</div>""")
        shell.on_click(self, "close", self.close)
        if e["open"]:
            shell.on_click(self, "open", lambda: shell.go_to("records", f"?dataset={e['open']['dataset']}"))
        if e["undoable"]:
            shell.on_click(self, "undo", lambda: asyncio.ensure_future(self.undo(activity_id)))

    def close(self):
        self.selected = None
        self.show_empty()
        self.draw()

    async def undo(self, activity_id):
        ok = await message.confirm("Undo this change? It will be put back the way it was, and the undo is logged too.",
                                   title="Undo change", ok_text="Undo")
        if not ok:
            return
        result = await self.backend.undo_activity_async(activity_id=activity_id)
        message.toast("Change undone" if result["ok"] else result["message"], kind="success" if result["ok"] else "warning")
        await self.load()
        await self.select(activity_id)
