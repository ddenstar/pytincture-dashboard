"""Shared pieces every page uses: the theme, the sidebar and the page header."""
import js
from pyodide.ffi import create_proxy
from wapyt import SidebarConfig, SidebarItem, SidebarSpacer, message

PAGES = {"overview", "datasets", "records", "import", "analytics", "export", "activity", "settings"}  # pages that exist so far
ROUTES = {"import": "import_data", "export": "export_data"}  # sidebar id -> page address, when they differ

NAV = [
    SidebarItem("overview", "Overview", "mdi-view-dashboard-outline"),
    SidebarItem("datasets", "Datasets", "mdi-database-outline"),
    SidebarItem("records", "Records", "mdi-table"),
    SidebarItem("import", "Import Data", "mdi-tray-arrow-down"),
    SidebarItem("analytics", "Analytics", "mdi-chart-bar"),
    SidebarItem("export", "Export Data", "mdi-tray-arrow-up"),
    SidebarItem("activity", "Activity", "mdi-history"),
    SidebarSpacer(),
    SidebarItem("settings", "Settings", "mdi-tune-variant"),
]

THEME = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
:root, [data-wapyt-theme="light"] {
  --wapyt-font-family: 'IBM Plex Sans', system-ui, sans-serif;
  --wapyt-bg: #f4f2ec;
  --wapyt-surface: #faf9f5;
  --wapyt-text: #1a1a1a;
  --wapyt-muted: #6b6a65;
  --wapyt-border: #d9d6cc;
  --wapyt-divider: #e4e1d8;
  --wapyt-accent: #1a1a1a;
  --wapyt-on-accent: #ffffff;
  --wapyt-sidebar-accent: #1a1a1a;
  --wapyt-radius: 2px;
}
body { background: var(--wapyt-bg); }
.page-header { display:flex; align-items:center; justify-content:space-between;
  padding:20px 32px; border-bottom:1px solid var(--wapyt-border); }
.page-header .crumb { font-size:12px; color:var(--wapyt-muted); }
.page-header h1 { margin:4px 0 0; font-size:20px; font-weight:600; }
.page-header .actions { display:flex; align-items:center; gap:12px; }
.page-header .asof { font-family:'IBM Plex Mono', monospace; font-size:12px; color:var(--wapyt-muted); }
.page-header input { width:240px; height:32px; padding:0 10px; border:1px solid var(--wapyt-border);
  border-radius:2px; background:#fff; font:inherit; font-size:13px; }
.page-header button { height:32px; padding:0 14px; border:0; border-radius:2px; background:#1a1a1a;
  color:#fff; font:inherit; font-size:13px; font-weight:500; cursor:pointer; }
.metrics { display:grid; grid-template-columns:repeat(4, 1fr); margin:0 32px;
  border-bottom:1px solid var(--wapyt-border); }
.metric { padding:14px 20px; border-left:1px solid var(--wapyt-border); }
.metric:first-child { border-left:0; padding-left:0; }
.metric .label { display:flex; align-items:center; gap:6px; font-size:12px; color:var(--wapyt-muted); }
.metric .value { margin-top:4px; font-size:26px; font-weight:500; letter-spacing:-0.01em; }
.metric .detail { margin-top:4px; font-size:12px; color:var(--wapyt-muted); }
.metric .detail a { color:var(--wapyt-text); }
.dot { width:8px; height:8px; display:inline-block; }
.dot.ok { background:#3f7d4e; }
.dot.warn { background:#b07a1a; }
.dot.err { background:#b3261e; }
.pad { padding:0 32px; }
.tabs { display:flex; align-items:center; gap:18px; padding:20px 0 10px; }
.tabs h2 { margin:0 8px 0 0; font-size:15px; font-weight:600; }
.tabs button { padding:2px 0; border:0; border-bottom:1px solid transparent; background:none;
  font:inherit; font-size:13px; color:var(--wapyt-muted); cursor:pointer; }
.tabs button.on { color:var(--wapyt-text); border-bottom-color:var(--wapyt-text); }
td.mono { font-family:'IBM Plex Mono', monospace; font-size:12px; }
.st-validated::before, .st-needs-review::before, .st-error::before {
  content:""; display:inline-block; width:8px; height:8px; margin-right:8px; }
.st-validated::before { background:#3f7d4e; }
.st-needs-review::before { background:#b07a1a; }
.st-error::before { background:#b3261e; }
.bottom { display:grid; grid-template-columns:5fr 8fr; gap:40px; padding:24px 0; }
.panel-head { display:flex; justify-content:space-between; align-items:baseline;
  padding:10px 0; border-top:1px solid var(--wapyt-text); }
.panel-head h2 { margin:0; font-size:15px; font-weight:600; }
.panel-head span { font-size:12px; color:var(--wapyt-muted); }
.bar { display:flex; gap:1px; height:10px; margin:6px 0 10px; }
.bar div { height:100%; }
.q0 { background:#1a1a1a; } .q1 { background:#6b6a65; } .q2 { background:#a3a097; } .q3 { background:#cfccc2; }
.qrow, .arow { display:grid; align-items:center; padding:8px 0; border-bottom:1px solid var(--wapyt-divider);
  font-size:13px; }
.qrow { grid-template-columns:1fr 100px 60px; }
.qrow .sw { display:inline-block; width:10px; height:10px; margin-right:12px; }
.num { text-align:right; font-family:'IBM Plex Mono', monospace; font-size:12px; }
.note { margin-top:10px; font-size:12px; color:var(--wapyt-muted); }
.arow { grid-template-columns:100px 1.3fr 1fr 1fr; }
.arow .t { font-family:'IBM Plex Mono', monospace; font-size:12px; color:var(--wapyt-muted); }
.arow .e { font-weight:500; }
.panel { background:var(--wapyt-surface); border:1px solid var(--wapyt-text); height:100%; overflow:auto;
  box-sizing:border-box; }
.panel .sec { padding:14px 16px; border-bottom:1px solid var(--wapyt-divider); }
.panel .sec h3 { margin:0 0 10px; font-size:13px; font-weight:500; display:flex; justify-content:space-between; }
.panel .sec h3 span { font-weight:400; color:var(--wapyt-muted); font-size:12px; }
.panel .title { display:flex; justify-content:space-between; align-items:center; font-size:17px; font-weight:500; }
.panel .sub { font-family:'IBM Plex Mono', monospace; font-size:12px; color:var(--wapyt-muted); margin:4px 0 8px; }
.panel .close { cursor:pointer; color:var(--wapyt-muted); font-size:14px; border:0; background:none; }
.panel .empty { padding:40px 16px; color:var(--wapyt-muted); font-size:13px; text-align:center; }
.stats { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
.stats .l { font-size:12px; color:var(--wapyt-muted); }
.stats .v { font-size:20px; margin-top:2px; }
.stats .v small { font-family:'IBM Plex Mono', monospace; font-size:11px; color:var(--wapyt-muted); margin-left:6px; }
.kv { display:flex; align-items:center; gap:8px; padding:4px 0; font-size:13px; }
.kv .grow { flex:1; }
.kv .m { font-family:'IBM Plex Mono', monospace; font-size:12px; white-space:nowrap; }
.kv .mut { color:var(--wapyt-muted); }
.schema { width:100%; border-collapse:collapse; font-family:'IBM Plex Mono', monospace; font-size:12px; }
.schema th { text-align:left; font-family:'IBM Plex Sans'; font-weight:400; color:var(--wapyt-muted); padding:3px 0; }
.schema td { padding:3px 0; } .schema .r { text-align:right; } .schema .t { color:var(--wapyt-muted); }
.actions { padding:16px; display:grid; gap:8px; }
.actions .row2 { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.btn { height:34px; border-radius:2px; font:inherit; font-size:13px; font-weight:500; cursor:pointer;
  border:1px solid var(--wapyt-border); background:var(--wapyt-surface); color:var(--wapyt-text); }
.btn.primary { background:#1a1a1a; border-color:#1a1a1a; color:#fff; }
.linkbtn { border:0; background:none; padding:0; font:inherit; font-size:12px; text-decoration:underline; cursor:pointer; color:var(--wapyt-text); text-align:left; }
.linkbtn.danger { color:#b3261e; }
.bulk { display:flex; align-items:center; gap:16px; padding:8px 16px; background:#1a1a1a; color:#fff; font-size:12px; }
.bulk button { border:0; background:none; color:#fff; font:inherit; text-decoration:underline; cursor:pointer; padding:0; }
.bulk .grow { flex:1; } .bulk .mut { color:#bfbfb8; }
.wapyt-toasts { top:24px; bottom:auto; left:auto; right:32px; transform:none; align-items:flex-end; }
.bad-warn { background:#faf1de; } .bad-dup { background:#efeee8; } .bad-err { background:#fae8e3; color:#b3261e; }
.iss-warn::before, .iss-dup::before, .iss-err::before, .iss-ok::before {
  content:""; display:inline-block; width:8px; height:8px; margin-right:8px; }
.iss-warn::before { background:#b07a1a; } .iss-dup::before { background:#8c8b85; }
.iss-err::before { background:#b3261e; } .iss-ok::before { background:#3f7d4e; }
.picker { display:flex; align-items:center; gap:12px; padding:14px 0 4px; }
.picker select { height:32px; padding:0 8px; border:1px solid var(--wapyt-border); border-radius:2px;
  background:#fff; font:inherit; font-size:13px; font-weight:500; }
.picker .info { font-family:'IBM Plex Mono', monospace; font-size:12px; color:var(--wapyt-muted); }
.explain { background:#fae8e3; padding:10px 12px; font-size:12px; margin-top:8px; }
.explain.warn { background:#faf1de; } .explain.dup { background:#efeee8; }
.explain .m { display:block; margin-top:4px; font-family:'IBM Plex Mono', monospace; font-size:11px; color:var(--wapyt-muted); }
.kv.bad { background:#fae8e3; padding:4px; } .kv.bad .m { color:#b3261e; }
"""


def header(title, show_import=False):
    button = '<button id="import-btn">+ Import dataset</button>' if show_import else ""
    return f"""
<div class="page-header">
  <div>
    <div class="crumb">Northgate Health Partners / Data Operations</div>
    <h1>{title}</h1>
  </div>
  <div class="actions">
    <span class="asof">Data as of 2026-12-09 14:28</span>
    <input placeholder="Search datasets and records">
    {button}
  </div>
</div>
"""


def go_to(page_id, query=""):
    """Open another page of the app, or say it is not built yet."""
    if page_id in PAGES:
        js.window.location.href = f"/{ROUTES.get(page_id, page_id)}/{query}"
    else:
        message.toast("That page is coming soon.")


def setup(window, active, title, show_import=False):
    """Add the theme, the sidebar and the header to a page."""
    style = js.document.createElement("style")
    style.textContent = THEME
    js.document.head.appendChild(style)
    window.set_theme("light")
    window.sidebar = window.add_sidebar("nav", SidebarConfig(title="Dashboard", items=NAV, active=active))
    window.sidebar.on_select(lambda p: go_to(p["id"]) if p["id"] != active else None)
    window.attach_html("header", header(title, show_import))


def on_click(window, element_id, handler):
    """Run a Python function when an HTML element is clicked."""
    proxy = create_proxy(lambda _e: handler())
    window._proxies.append(proxy)
    js.document.getElementById(element_id).addEventListener("click", proxy)
