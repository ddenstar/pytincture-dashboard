import asyncio

import js
import widget
from wapyt import CellConfig, LayoutConfig, MainWindow, message

import shell
from dashboard_backend import DashboardData

RANGES = [(7, "7 days"), (30, "30 days"), (90, "90 days"), (365, "Year")]
COLOR = {"warn": "#b07a1a", "dup": "#8c8b85", "err": "#b3261e", "ok": "#1a1a1a"}
ISSUE_LABEL = {"warn": "Missing values", "dup": "Duplicate records", "err": "Out of range"}
KIND_WORD = {"warn": "Missing", "dup": "Duplicate", "err": "Out of range"}

CSS = """
.an{padding:20px 32px 24px;display:grid;gap:20px}
.an .bar-tools{display:flex;align-items:center;gap:16px}
.an .seg{display:flex;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff}
.an .seg button{border:0;background:none;padding:6px 12px;font:inherit;font-size:12px;cursor:pointer}
.an .seg button.on{background:#1a1a1a;color:#fff;font-weight:500}
.an .range{font-family:'IBM Plex Mono',monospace;font-size:12px;color:var(--wapyt-muted)}
.an select{height:30px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;font:inherit;font-size:12px;padding:0 6px}
.an .kpis{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid #1a1a1a;border-bottom:1px solid var(--wapyt-border)}
.an .kpis div.k{padding:14px 20px 14px 0}.an .kpis div.k+div.k{padding-left:20px;border-left:1px solid var(--wapyt-border)}
.an .kpis .l{font-size:12px;color:var(--wapyt-muted)}.an .kpis .v{font-size:26px;margin:4px 0}
.an .kpis .d{font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--wapyt-muted)}
.an .row{display:grid;grid-template-columns:1fr 360px;gap:20px}
.an .card{background:var(--wapyt-surface);border:1px solid #1a1a1a;padding:16px 20px 18px}
.an .card h3{margin:0 0 12px;font-size:14px;font-weight:500;display:flex;justify-content:space-between}
.an .card h3 span{font-size:12px;font-weight:400;color:var(--wapyt-muted)}
.an .legend{display:flex;gap:14px;font-size:12px;color:var(--wapyt-muted);margin-bottom:10px}
.an .plot{display:flex;align-items:flex-end;gap:3px;height:170px;border-bottom:1px solid #1a1a1a}
.an .plot .col{flex:1;display:flex;flex-direction:column;justify-content:flex-end;min-width:1px}
.an .plot .col:hover{opacity:.7}
.an .axis{display:flex;justify-content:space-between;font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--wapyt-muted);margin-top:6px}
.an .track{height:8px;background:#ecebe5;margin-top:6px}.an .track div{height:100%}
.an .iss{margin-bottom:14px}.an .iss .t{display:flex;font-size:13px}.an .iss .t .grow{flex:1}
.an .mono{font-family:'IBM Plex Mono',monospace;font-size:12px}.an .mut{color:var(--wapyt-muted)}
.an .rate{display:grid;grid-template-columns:180px 1fr 60px 70px;gap:12px;align-items:center;font-size:13px;padding:3px 0}
.an .rate.sel{font-weight:500}
.an .rate .track{margin:0}
.an .colrow{display:flex;align-items:center;gap:10px;padding:6px 0;border-bottom:1px solid var(--wapyt-divider)}
.an .colrow .grow{flex:1}.an .colrow small{display:block;font-size:11px;color:var(--wapyt-muted)}
.an .note{font-size:11px;color:var(--wapyt-muted);margin-top:8px}
"""


def dot(color):
    return f"<span class='dot' style='background:{color}'></span>"


class analytics(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="main", grow=1),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "analytics", "Analytics", responsive=True)
        style = js.document.createElement("style")
        style.textContent = CSS
        js.document.head.appendChild(style)
        self.backend = DashboardData()
        self.days = 30
        self.dataset_id = ""
        self.data = None
        asyncio.ensure_future(self.load())

    async def load(self):
        self.data = await self.backend.analytics_async(days=self.days, dataset_id=self.dataset_id)
        self.draw()

    # ---------- drawing
    def draw(self):
        a = self.data
        ranges = "".join(f"<button id='range-{d}' class='{'on' if d == self.days else ''}'>{l}</button>" for d, l in RANGES)
        options = "<option value=''>All datasets</option>" + "".join(
            f"<option value='{d['id']}' {'selected' if d['id'] == self.dataset_id else ''}>{d['name']}</option>" for d in a["datasets"])
        kpis = "".join(f"<div class='k'><div class='l'>{l}</div><div class='v'>{v}</div><div class='d'>{d}</div></div>"
                       for l, v, d in a["kpis"])
        self.attach_html("main", f"""
<div class='an'>
  <div class='bar-tools'>
    <div class='seg'>{ranges}</div><span class='range'>{a['range']}</span><span style='flex:1'></span>
    <select id='ds-filter'>{options}</select>
    <button class='btn primary' id='export' style='padding:0 14px;height:30px;font-size:12px'>Export report</button>
  </div>
  <div class='kpis'>{kpis}</div>
  <div class='row'>{self.chart()}{self.issues()}</div>
  <div class='row'>{self.rates()}{self.columns()}</div>
</div>""")
        for d, _l in RANGES:
            shell.on_click(self, f"range-{d}", lambda d=d: self.set_range(d))
        shell.on_click(self, "export", self.export)
        self.watch_filter()

    def chart(self):
        series = self.data["series"]
        top = max((p["valid"] + p["flagged"] for p in series), default=0) or 1
        cols = "".join(
            f"<div class='col' title='{p['label']}: {p['valid'] + p['flagged']:,} rows, {p['flagged']:,} flagged'>"
            f"<div style='height:{p['flagged'] / top * 165:.1f}px;background:{COLOR['warn']}'></div>"
            f"<div style='height:{p['valid'] / top * 165:.1f}px;background:#1a1a1a'></div></div>" for p in series)
        mid = series[len(series) // 2]["label"]
        return (f"<div class='card'><h3>Records imported per day<span>Validated vs. flagged</span></h3>"
                f"<div class='legend'><span>{dot('#1a1a1a')} Validated</span><span>{dot(COLOR['warn'])} Flagged</span></div>"
                f"<div class='plot'>{cols}</div><div class='axis'><span>{series[0]['label']}</span><span>{mid}</span>"
                f"<span>{series[-1]['label']}</span></div></div>")

    def issues(self):
        i = self.data["issues"]
        total = sum(i.values()) or 1
        rows = "".join(
            f"<div class='iss'><div class='t'><span>{ISSUE_LABEL[k]}</span><span class='grow'></span>"
            f"<span class='mono'>{i[k]:,}</span><span class='mono mut' style='width:44px;text-align:right'>{i[k] / total * 100:.0f}%</span></div>"
            f"<div class='track'><div style='width:{i[k] / total * 100:.1f}%;background:{COLOR[k]}'></div></div></div>"
            for k in ("warn", "dup", "err"))
        return f"<div class='card'><h3>Issues by type<span>{total:,} · all time</span></h3>{rows}</div>"

    def rates(self):
        rows = []
        for r in self.data["rates"]:
            sel = "sel" if r["id"] == self.dataset_id else ""
            if r["rate"] is None:
                rows.append(f"<div class='rate {sel}'><span>{r['name']}</span><div class='track'></div>"
                            f"<span class='mono' style='color:#b3261e;text-align:right'>Failed</span><span class='mono mut' style='text-align:right'>—</span></div>")
                continue
            width = max(0, min(100, (r["rate"] - 90) * 10))
            color = "#1a1a1a" if r["rate"] >= 97 else COLOR["warn"]
            rows.append(f"<div class='rate {sel}'><span>{r['name']}</span><div class='track'><div style='width:{width:.1f}%;background:{color}'></div></div>"
                        f"<span class='mono' style='text-align:right'>{r['rate']:.1f}%</span>"
                        f"<span class='mono mut' style='text-align:right'>{r['records']:,}</span></div>")
        return (f"<div class='card'><h3>Pass rate by dataset<span>all time</span></h3>{''.join(rows)}"
                "<div class='note'>Bar scale starts at 90%.</div></div>")

    def columns(self):
        rows = "".join(
            f"<div class='colrow'>{dot(COLOR[k])}<div><span class='mono'>{col}</span><small>{ds} · {KIND_WORD[k]}</small></div>"
            f"<span class='grow'></span><span class='mono'>{n:,}</span></div>" for col, ds, k, n in self.data["top_columns"])
        return (f"<div class='card'><h3>Columns with most issues</h3>{rows or '<span class=mut>No issues.</span>'}"
                "<div class='note'><button class='linkbtn' id='to-records'>Open in Records →</button></div></div>")

    # ---------- controls
    def watch_filter(self):
        select = js.document.getElementById("ds-filter")

        def changed(_event):
            self.dataset_id = select.value
            asyncio.ensure_future(self.load())

        proxy = shell.create_proxy(changed)
        self._proxies.append(proxy)
        select.addEventListener("change", proxy)
        shell.on_click(self, "to-records", lambda: shell.go_to("records", f"?dataset={self.dataset_id}" if self.dataset_id else ""))

    def set_range(self, days):
        self.days = days
        asyncio.ensure_future(self.load())

    def export(self):
        """Download the daily numbers shown in the chart as a CSV file."""
        lines = ["date,validated,flagged"] + [f"{p['label']},{p['valid']},{p['flagged']}" for p in self.data["series"]]
        blob = js.Blob.new(["\n".join(lines)], js.Object.fromEntries([["type", "text/csv"]]))
        link = js.document.createElement("a")
        link.href = js.URL.createObjectURL(blob)
        link.download = f"analytics_{self.days}_days.csv"
        link.click()
        message.toast(f"Downloaded {link.download}", kind="success")
