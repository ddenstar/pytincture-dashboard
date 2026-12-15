import asyncio
import copy
import json

import js
import widget
from wapyt import CellConfig, LayoutConfig, MainWindow, message

import shell
from dashboard_backend import DashboardData

COLOR = {"warn": "#b07a1a", "err": "#b3261e", "ok": "#3f7d4e", "dup": "#8c8b85"}
# key, name, description, flags as (kind, label)
RULES = [
    ("required", "Required fields", "Every row must have a value", ("warn", "Missing value")),
    ("range", "Amount range", "amount_billed must be in range", ("err", "Out of range")),
    ("date_fix", "Date format", "Dates must be YYYY-MM-DD", ("ok", "Fixed on import")),
    ("duplicates", "Duplicate records", "Same claim_id appears twice", ("dup", "Duplicate")),
    ("future", "No future dates", "service_date can't be after today", ("err", "Out of range")),
    ("payers", "Valid payer codes", "payer_code must be a known payer", ("warn", "Invalid value")),
]

CSS = """
.pad-left{padding:24px 0 24px 32px}.pad-detail{padding:24px 32px 24px 24px}
.st{height:100%;display:flex;flex-direction:column}
.st .body{flex:1;overflow:auto}
.st .intro{padding:16px 20px 8px}.st .intro h2{margin:0 0 4px;font-size:15px;font-weight:500}
.st .intro p{margin:0;font-size:12px;color:var(--wapyt-muted)}
.st table{width:100%;border-collapse:collapse;font-size:13px}
.st th{text-align:left;font-weight:500;font-size:12px;color:var(--wapyt-muted);padding:10px 12px;border-bottom:1px solid var(--wapyt-border)}
.st th:first-child,.st td:first-child{padding-left:20px}.st th:last-child,.st td:last-child{padding-right:20px}
.st td{padding:12px;border-bottom:1px solid var(--wapyt-divider);vertical-align:middle}
.st tr.off td{color:var(--wapyt-muted)}.st tr.dirty td{background:#efeee8}
.st td b{display:block;font-weight:500}.st td small{font-size:12px;color:var(--wapyt-muted)}
.st .m{font-family:'IBM Plex Mono',monospace;font-size:11px}
.st .chips{display:flex;flex-wrap:wrap;gap:6px}
.st .chip{padding:3px 8px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;cursor:pointer;
  font-family:'IBM Plex Mono',monospace;font-size:11px;color:var(--wapyt-muted)}
.st .chip.on{border-color:#1a1a1a;color:var(--wapyt-text)}
.st input.num{width:84px;height:28px;padding:0 8px;border:1px solid var(--wapyt-border);border-radius:2px;font-family:'IBM Plex Mono',monospace;font-size:12px}
.st input.txt{width:100%;box-sizing:border-box;height:28px;padding:0 8px;border:1px solid var(--wapyt-border);border-radius:2px;font-family:'IBM Plex Mono',monospace;font-size:11px}
.sw{appearance:none;-webkit-appearance:none;width:30px;height:16px;border-radius:8px;background:#d6d5cc;position:relative;cursor:pointer;margin:0}
.sw::after{content:"";position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:50%;background:#fff;transition:left .15s}
.sw:checked{background:#1a1a1a}.sw:checked::after{left:16px}
.st .foot{display:flex;align-items:center;gap:12px;padding:14px 20px;border-top:1px solid var(--wapyt-border);font-size:12px}
.st .foot .grow{flex:1}.st .foot .btn{padding:0 16px;white-space:nowrap}.st .foot .status{white-space:nowrap}
.st td.flag{white-space:nowrap}.st .foot .mut{color:var(--wapyt-muted)}
.panel .row-sw{display:flex;align-items:center;gap:8px;padding:6px 0;font-size:13px}.panel .row-sw .grow{flex:1}
.panel .field{display:grid;gap:4px;margin-bottom:10px}.panel .field label{font-size:12px;color:var(--wapyt-muted)}
.panel .field input{height:30px;padding:0 10px;border:1px solid var(--wapyt-border);border-radius:2px;background:#fff;font:inherit;font-size:13px}
.btn.danger{border-color:#b3261e;color:#b3261e;padding:0 16px}
"""


def dot(color):
    return f"<span class='dot' style='background:{color}'></span>"


class settings(MainWindow):
    layout_config = LayoutConfig(borderless=True, cols=[
        CellConfig(id="nav", width=232),
        CellConfig(id="content", grow=1, rows=[
            CellConfig(id="header", height=92),
            CellConfig(id="work", grow=1, cols=[
                CellConfig(id="main", grow=1, css="pad-left"),
                CellConfig(id="side", width=372, css="pad-detail"),
            ]),
        ]),
    ])

    def load_ui(self):
        self._proxies = []
        shell.setup(self, "settings", "Settings", responsive=True)
        style = js.document.createElement("style")
        style.textContent = CSS
        js.document.head.appendChild(style)
        self.backend = DashboardData()
        self.saved = None     # settings as stored on the server
        self.draft = None     # settings being edited on this page
        self.impact = None
        asyncio.ensure_future(self.load())

    async def load(self):
        self.saved = await self.backend.get_settings_async()
        self.draft = copy.deepcopy(self.saved)
        self.impact = None
        self.draw()

    # ---------- what changed
    def changed_rules(self):
        return [k for k, *_ in RULES if json.dumps(self.draft["rules"][k], sort_keys=True)
                != json.dumps(self.saved["rules"][k], sort_keys=True)]

    def unsaved(self):
        n = len(self.changed_rules())
        n += sum(1 for part in ("general", "notify") if self.draft[part] != self.saved[part])
        return n

    # ---------- drawing
    def draw(self):
        r = self.draft["rules"]
        dirty = self.changed_rules()
        rows = ""
        for key, name, desc, (kind, flag) in RULES:
            rule = r[key]
            rows += (f"<tr class='{'' if rule['on'] else 'off'} {'dirty' if key in dirty else ''}'>"
                     f"<td><b>{name}</b><small>{desc}</small></td><td class='m'>{self.applies(key)}</td>"
                     f"<td>{self.setting(key, rule)}</td><td class='flag'>{dot(COLOR[kind])} {flag}</td>"
                     f"<td><input type='checkbox' class='sw' id='on-{key}' {'checked' if rule['on'] else ''}></td></tr>")
        n = self.unsaved()
        if n and self.impact:
            effect = (f"<span class='mut'>These rules flag <b>{self.impact['proposed']:,}</b> sample and imported rows "
                      f"(now {self.impact['now']:,}).</span>")
        else:
            effect = "<span class='mut'>All changes saved.</span>" if not n else ""
        status = f"<span class='status'>{dot(COLOR['warn'])} {n} unsaved change{'s' if n != 1 else ''}</span>" if n else ""
        self.attach_html("main", f"""
<div class='panel st'>
  <div class='body'>
    <div class='intro'><h2>Validation rules</h2><p>These checks decide which rows are flagged on the Records page and in new
      imports. Changes apply as soon as you save. The built-in totals on Overview are fixed demo numbers and don't change.</p></div>
    <table><tr><th>Rule</th><th>Applies to</th><th>Setting</th><th>Flags as</th><th>On</th></tr>{rows}</table>
  </div>
  <div class='foot'>{status}{effect}<span class='grow'></span>
    <button class='btn' id='discard' {'disabled' if not n else ''}>Discard</button>
    <button class='btn primary' id='save' {'disabled' if not n else ''}>Save and re-check all</button></div>
</div>""")
        self.draw_side()
        self.wire()

    def applies(self, key):
        return {"required": ", ".join(self.draft["rules"]["required"]["fields"]) or "—", "range": "amount_billed",
                "date_fix": "service_date", "duplicates": "claim_id", "future": "service_date", "payers": "payer_code"}[key]

    def setting(self, key, rule):
        if key == "required":
            return "<div class='chips'>" + "".join(
                f"<button class='chip {'on' if f in rule['fields'] else ''}' id='req-{f}'>{f}</button>"
                for f in self.draft["fields"]) + "</div>"
        if key == "range":
            return (f"<input class='num' id='range-min' value='{rule['min']}'> <span class='mut'>to</span> "
                    f"<input class='num' id='range-max' value='{rule['max']}'>")
        if key == "date_fix":
            return "<small>Converts MM/DD/YYYY to YYYY-MM-DD when importing</small>"
        if key == "duplicates":
            return "<small>Keep the first, flag the rest</small>"
        if key == "payers":
            return f"<input class='txt' id='payer-codes' value='{', '.join(rule['codes'])}'>"
        return "<small>—</small>"

    def draw_side(self):
        g, n = self.draft["general"], self.draft["notify"]
        switch = lambda key, label: (f"<div class='row-sw'><span>{label}</span><span class='grow'></span>"
                                     f"<input type='checkbox' class='sw' id='notify-{key}' {'checked' if n[key] else ''}></div>")
        field = lambda key, label: (f"<div class='field'><label>{label}</label>"
                                    f"<input id='general-{key}' value='{g[key].replace(chr(39), '')}'></div>")
        self.attach_html("side", f"""
<div class='panel'>
  <div class='sec'><h3>Workspace</h3>{field('workspace', 'Workspace name')}{field('team', 'Team')}{field('timezone', 'Time zone')}</div>
  <div class='sec'><h3>Notifications</h3>{switch('import_failed', 'Email me when an import fails')}
    {switch('daily_summary', 'Daily summary of new issues')}{switch('weekly_report', 'Weekly analytics report')}
    <div class='mut' style='font-size:11px;margin-top:6px'>Saved with your settings. This demo has no email server, so nothing is sent.</div></div>
  <div class='sec'><h3>Danger zone</h3>
    <div class='mut' style='font-size:12px;margin-bottom:10px'>Removes every import, fix, export, setting and activity entry,
      and restores the demo datasets.</div>
    <button class='btn danger' id='reset'>Reset demo data</button></div>
</div>""")

    # ---------- controls
    def wire(self):
        rules = self.draft["rules"]
        for key, *_ in RULES:
            shell.on_click(self, f"on-{key}", lambda key=key: self.change(lambda: rules[key].update(on=not rules[key]["on"])))
        for f in self.draft["fields"]:
            shell.on_click(self, f"req-{f}", lambda f=f: self.toggle_required(f))
        self.watch("range-min", lambda v: self.change(lambda: rules["range"].update(min=self.number(v, rules["range"]["min"]))))
        self.watch("range-max", lambda v: self.change(lambda: rules["range"].update(max=self.number(v, rules["range"]["max"]))))
        self.watch("payer-codes", lambda v: self.change(
            lambda: rules["payers"].update(codes=[c.strip().upper() for c in v.split(",") if c.strip()])))
        for key in self.draft["notify"]:
            shell.on_click(self, f"notify-{key}", lambda key=key: self.change(
                lambda: self.draft["notify"].update({key: not self.draft["notify"][key]})))
        for key in self.draft["general"]:
            self.watch(f"general-{key}", lambda v, key=key: self.change(lambda: self.draft["general"].update({key: v.strip()})))
        shell.on_click(self, "discard", self.discard)
        shell.on_click(self, "save", lambda: asyncio.ensure_future(self.save()))
        shell.on_click(self, "reset", lambda: asyncio.ensure_future(self.reset()))

    def watch(self, element_id, handler):
        element = js.document.getElementById(element_id)
        if element is None:
            return

        def fired(_event):
            handler(element.value)

        proxy = shell.create_proxy(fired)
        self._proxies.append(proxy)
        element.addEventListener("change", proxy)

    @staticmethod
    def number(text, fallback):
        try:
            value = float(str(text).replace(",", ""))
            return int(value) if value.is_integer() else value
        except ValueError:
            message.toast("Enter a number.", kind="warning")
            return fallback

    def toggle_required(self, field):
        fields = self.draft["rules"]["required"]["fields"]
        order = self.draft["fields"]
        chosen = [f for f in fields if f != field] if field in fields else fields + [field]
        self.change(lambda: self.draft["rules"]["required"].update(fields=[f for f in order if f in chosen]))

    def change(self, apply):
        apply()
        self.draw()
        asyncio.ensure_future(self.check_impact())

    async def check_impact(self):
        if not self.changed_rules():
            self.impact = None
            return
        self.impact = await self.backend.rules_impact_async(rules=self.draft["rules"])
        self.draw()

    def discard(self):
        self.draft = copy.deepcopy(self.saved)
        self.impact = None
        self.draw()

    async def save(self):
        result = await self.backend.save_settings_async(rules=self.draft["rules"], general=self.draft["general"],
                                                        notify=self.draft["notify"])
        if not result["ok"]:
            message.toast(result["message"], kind="warning")
            return
        message.toast("Settings saved. Every page now uses the new rules.", kind="success")
        await self.load()

    async def reset(self):
        ok = await message.confirm("Reset all demo data? Every import, fix, export, setting and activity entry will be "
                                   "removed. This can't be undone.", title="Reset demo data", ok_text="Reset", danger=True)
        if not ok:
            return
        await self.backend.reset_demo_data_async()
        message.toast("Demo data reset", kind="success")
        await self.load()
