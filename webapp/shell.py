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
/* ---------- small screens (only pages that opt in with responsive=True) ---------- */
.mbar, .scrim, .cards, .asof2 { display:none; }
body .drawer-close { display:none !important; }
#wapyt-cell-el-cards { display:none !important; }
@media (max-width: 1024px) {
  body.rs #wapyt-cell-el-nav { flex:0 0 64px !important; }
  body.rs .wapyt-sidebar-title, body.rs .wapyt-sidebar-toggle, body.rs .wapyt-sidebar-label { display:none; }
  body.rs .wapyt-sidebar-item { justify-content:center; padding-left:0; padding-right:0; }
  body.rs .wapyt-sidebar { width:64px !important; min-width:0 !important; }
  body.rs .wapyt-sidebar-header { min-height:20px; }
  body.rs .wapyt-sidebar-list { width:auto !important; }
  body.rs #wapyt-cell-el-content .wapyt-cell:not(#wapyt-cell-el-table) { flex:0 0 auto !important; }
  body.rs .page-header { padding:16px 24px; gap:12px; }
  body.rs .page-header .actions .asof { display:none; }
  body.rs .asof2 { display:block; margin-top:4px; font-family:'IBM Plex Mono', monospace; font-size:12px; color:var(--wapyt-muted); }
  body.rs .page-header input { width:170px; }
  body.rs .metrics { margin:0 24px; }
  body.rs .metric .value { font-size:22px; }
  body.rs .pad { padding:0 24px; }
  body.rs .bottom { grid-template-columns:1fr 1fr; gap:24px; }
  body.rs .arow { grid-template-columns:1fr auto; grid-template-areas:"e t" "d r"; row-gap:2px; padding:10px 0; }
  body.rs .arow .e { grid-area:e; } body.rs .arow .t { grid-area:t; text-align:right; }
  body.rs .arow .d { grid-area:d; color:var(--wapyt-muted); font-size:12px; } body.rs .arow .num { grid-area:r; }
  body.page-overview #wapyt-cell-el-table [data-column-id="id"],
  body.page-overview #wapyt-cell-el-table [data-column-id="source"],
  body.page-overview #wapyt-cell-el-table [data-column-id="flagged"] { display:none; }
  .wapyt-modal { max-width:calc(100vw - 24px); }
}
@media (max-width: 640px) {
  body.rs { margin:0; }
  body.rs #maindiv { height:auto !important; }
  body.rs .wapyt-layout-root { flex-direction:column !important; height:auto !important; }
  body.rs #wapyt-cell-el-content, body.rs #wapyt-cell-el-content .wapyt-cell { flex:0 0 auto !important; height:auto !important; }
  body.rs .wapyt-cell-inner, body.rs .wapyt-cell-body, body.rs .wapyt-nested { height:auto !important; overflow:visible !important; }
  /* sidebar becomes a slide-in drawer */
  body.rs #wapyt-cell-el-nav { position:fixed !important; top:0; left:0; bottom:0; width:280px; flex:none !important;
    z-index:60; background:var(--wapyt-bg); border-right:1px solid var(--wapyt-border);
    transform:translateX(-102%); transition:transform .2s ease; }
  body.rs #wapyt-cell-el-nav .wapyt-cell-inner, body.rs #wapyt-cell-el-nav .wapyt-cell-body { height:100% !important; }
  body.rs.menu-open #wapyt-cell-el-nav { transform:none; }
  body.rs .wapyt-sidebar-title, body.rs .wapyt-sidebar-label { display:inline; }
  body.rs .wapyt-sidebar-item { justify-content:flex-start; padding:12px; font-size:15px; }
  body.rs .wapyt-sidebar-header { display:flex; justify-content:space-between; align-items:center; padding:14px 16px; }
  body.rs .wapyt-sidebar { width:100% !important; }
  body.rs .page-header .actions { display:block; padding:0; }
  body.rs .drawer-close { display:block !important; border:0; background:none; font-size:22px; cursor:pointer; color:var(--wapyt-text); }
  body.rs .scrim { display:block; position:fixed; inset:0; z-index:55; background:rgba(26,26,26,.45);
    opacity:0; pointer-events:none; transition:opacity .2s ease; }
  body.rs.menu-open .scrim { opacity:1; pointer-events:auto; }
  /* top bar */
  body.rs .mbar { display:flex; align-items:center; gap:12px; padding:10px 16px; background:var(--wapyt-bg);
    border-bottom:1px solid var(--wapyt-border); }
  body.rs .mbar b { flex:1; font-size:16px; font-weight:600; }
  body.rs .mbar .menu { border:0; background:none; font-size:22px; padding:0; cursor:pointer; color:var(--wapyt-text); }
  body.rs .mbar .imp { height:32px; padding:0 12px; border:0; border-radius:2px; background:#1a1a1a; color:#fff;
    font:inherit; font-size:12px; font-weight:500; }
  body.rs .page-header { display:block; padding:16px 16px 0; border-bottom:0; }
  body.rs .page-header h1 { font-size:24px; }
  body.rs .page-header .actions { margin-top:14px; }
  body.rs .page-header .actions button { display:none; }
  body.rs .page-header input { width:100%; height:38px; box-sizing:border-box; }
  body.rs .metrics { grid-template-columns:1fr 1fr; margin:16px 16px 0; background:#fff; border:1px solid var(--wapyt-border); }
  body.rs .metric, body.rs .metric:first-child { padding:12px; border-left:0; }
  body.rs .metric:nth-child(2n) { border-left:1px solid var(--wapyt-border); }
  body.rs .metric:nth-child(n+3) { border-top:1px solid var(--wapyt-border); }
  body.rs .metric .value { font-size:20px; }
  body.rs .pad { padding:0 16px; }
  body.rs .tabs { flex-wrap:wrap; gap:8px 14px; padding:20px 0 4px; }
  body.rs .tabs h2 { width:100%; }
  body.page-overview #wapyt-cell-el-table { display:none !important; }
  body.rs #wapyt-cell-el-cards { display:block !important; }
  body.rs .cards { display:block; background:#fff; border:1px solid var(--wapyt-border); margin-top:10px; }
  body.rs .cards input { box-sizing:border-box; width:calc(100% - 28px); height:38px; margin:14px; padding:0 10px;
    border:1px solid var(--wapyt-border); border-radius:2px; font:inherit; font-size:13px; }
  .card { padding:12px 14px; border-top:1px solid var(--wapyt-divider); display:grid; gap:5px; }
  .card .l1 { display:flex; gap:8px; } .card .l1 b { flex:1; font-weight:500; font-size:14px; }
  .card .m { font-family:'IBM Plex Mono', monospace; font-size:11px; color:var(--wapyt-muted); }
  .card .l1 .n { font-family:'IBM Plex Mono', monospace; font-size:13px; }
  .card .st { font-size:12px; } .card .st .m { margin-left:6px; }
  .card .l4 { display:flex; align-items:center; gap:14px; } .card .l4 .m { flex:1; }
  .card a { color:var(--wapyt-text); font-size:13px; }
  .cards .empty { padding:24px 14px; color:var(--wapyt-muted); font-size:13px; border-top:1px solid var(--wapyt-divider); }
  body.rs .bottom { grid-template-columns:1fr; gap:24px; }
  body.rs .wapyt-toasts { left:12px; right:12px; top:12px; }
}
/* ---------- short windows: keep the Overview table visible and let the page scroll ---------- */
@media (min-width: 641px) {
  body.page-overview #wapyt-cell-el-table { min-height:300px !important; }
}
/* ---------- all pages: stack the side panel under the main area ---------- */
@media (max-width: 1024px) {
  body.rs:not(.page-overview) #maindiv { height:auto !important; }
  body.rs:not(.page-overview) .wapyt-layout-root { height:auto !important; min-height:100vh; }
  body.rs:not(.page-overview) #wapyt-cell-el-content .wapyt-cell { flex:0 0 auto !important; height:auto !important; }
  body.rs:not(.page-overview) #wapyt-cell-el-content { height:auto !important; min-width:0 !important; }
  body.rs:not(.page-overview) #wapyt-cell-el-content .wapyt-cell-inner,
  body.rs:not(.page-overview) #wapyt-cell-el-content .wapyt-cell-body,
  body.rs:not(.page-overview) #wapyt-cell-el-content .wapyt-nested { height:auto !important; overflow:visible !important; }
  body.rs #wapyt-cell-el-work > .wapyt-cell-inner > .wapyt-cell-body > .wapyt-nested,
  body.rs #wapyt-cell-el-work .wapyt-nested { flex-direction:column !important; }
  body.rs #wapyt-cell-el-work .wapyt-cell { width:auto !important; }
  body.rs .pad-left { padding:16px 24px 0 !important; }
  body.rs .pad-detail { padding:16px 24px 24px !important; }
  body.rs:not(.page-overview) #wapyt-cell-el-content #wapyt-cell-el-table { height:60vh !important; }
  body.rs:not(.page-overview) #wapyt-cell-el-content #wapyt-cell-el-table .wapyt-cell-inner,
  body.rs:not(.page-overview) #wapyt-cell-el-content #wapyt-cell-el-table .wapyt-cell-body { height:100% !important; overflow:hidden !important; }
  body.rs #wapyt-cell-el-table .wapyt-datatable-scroll { overflow:auto !important; }
  body.rs .panel { height:auto; }
}
@media (max-width: 640px) {
  body.rs .pad-left { padding:12px 16px 0 !important; }
  body.rs .pad-detail { padding:12px 16px 24px !important; }
  body.rs:not(.page-overview) #wapyt-cell-el-content #wapyt-cell-el-table { height:62vh !important; }
  body.rs .wapyt-datatable-table { min-width:560px; }
}
@media (min-width: 641px) and (max-width: 1024px) {
  body.rs:not(.page-overview) #wapyt-cell-el-content { flex:1 1 0 !important; }
}
/* ---------- page-specific phone rules ---------- */
@media (max-width: 1024px) {
  body.rs .wiz, body.rs .ex, body.rs .st, body.rs .log { height:auto; }
  body.rs .wiz .body, body.rs .ex .body, body.rs .st .body, body.rs .log .list { overflow:visible; }
  body.rs .an { padding:16px 24px 24px; }
  body.rs .an .row { grid-template-columns:1fr; }
  body.rs .an .bar-tools { flex-wrap:wrap; gap:10px; } body.rs .an .seg button { white-space:nowrap; }
  body.rs .log .tools { flex-wrap:wrap; } body.rs .log .tools .tabs { flex-wrap:wrap; }
  body.rs .an .kpis { grid-template-columns:1fr 1fr; }
  body.rs .an .kpis div.k:nth-child(3) { padding-left:0; border-left:0; }
  body.rs .an .kpis div.k:nth-child(n+3) { border-top:1px solid var(--wapyt-border); }
}
@media (max-width: 640px) {
  /* Datasets */
  body.page-datasets #wapyt-cell-el-table [data-column-id="source"],
  body.page-datasets #wapyt-cell-el-table [data-column-id="updated"] { display:none; }
  body.page-datasets .wapyt-datatable-table, body.page-overview .wapyt-datatable-table { min-width:0; }
  body.page-datasets.rs #wapyt-cell-el-content #wapyt-cell-el-table { height:auto !important; }
  body.page-datasets.rs #wapyt-cell-el-content #wapyt-cell-el-table .wapyt-cell-inner,
  body.page-datasets.rs #wapyt-cell-el-content #wapyt-cell-el-table .wapyt-cell-body { height:auto !important; }
  body.page-datasets [data-column-id="records"] { width:76px !important; }
  body.page-datasets [data-column-id="status"] { width:112px !important; }
  body.rs .tabs .bulk { flex-wrap:wrap; gap:8px 14px; }
  body.rs .actions .row2 { grid-template-columns:1fr 1fr; }
  /* Records */
  body.page-records .picker { flex-wrap:wrap; }
  body.page-records .picker select { width:100%; height:38px; }
  body.page-records .tabs { padding-top:10px !important; }
  /* Import */
  body.page-import .steps { gap:6px; padding:14px; }
  body.page-import .steps .s { font-size:0; gap:0; }
  body.page-import .steps .s.on { font-size:12px; gap:8px; }
  body.page-import .steps .line { flex:0 0 10px; }
  body.page-import .drop { margin:16px 14px; padding:32px 14px; }
  body.page-import .map select { width:120px; }
  body.page-import .map { display:block; overflow-x:auto; width:auto; }
  body.rs .foot { flex-wrap:wrap; }
  body.rs .wiz .foot .btn, body.rs .ex .foot .btn { flex:1; }
  body.rs .wiz .foot .grow, body.rs .ex .foot .grow { display:none; }
  /* Analytics */
  body.rs .an { padding:12px 16px 24px; gap:14px; }
  body.rs .an .bar-tools { flex-wrap:wrap; gap:10px; }
  body.rs .an .seg { width:100%; } body.rs .an .seg button { flex:1; padding:8px 0; }
  body.rs .an .bar-tools > span[style] { display:none; }
  body.rs .an select, body.rs .an .bar-tools .btn { width:100%; height:36px !important; }
  body.rs .an .kpis { background:#fff; border:1px solid var(--wapyt-border); }
  body.rs .an .kpis div.k { padding:12px !important; }
  body.rs .an .kpis div.k:nth-child(2n) { border-left:1px solid var(--wapyt-border); }
  body.rs .an .kpis .v { font-size:20px; }
  body.rs .an .card { padding:14px; }
  body.rs .an .plot { gap:1px; height:130px; }
  body.rs .an .rate { grid-template-columns:1fr auto auto; row-gap:4px; padding:6px 0; }
  body.rs .an .rate .track { grid-column:1 / -1; grid-row:2; }
  /* Export */
  body.rs .ex .sets { grid-template-columns:1fr; }
  body.rs .ex .top, body.rs .ex .sec, body.rs .ex .foot { padding-left:14px; padding-right:14px; }
  body.rs .ex .foot .mono { width:100%; }
  body.page-export .panel table, body.page-export .ex table { display:block; overflow-x:auto; max-width:100%; }
  /* Activity */
  body.rs .log .tools { flex-wrap:wrap; gap:10px; padding:12px 14px; }
  body.rs .log .tools .tabs { flex-wrap:wrap; gap:8px 14px; width:100%; }
  body.rs .log .tools .tabs h2 { display:none; }
  body.rs .log .tools .grow { display:none; }
  body.rs .log .tools select, body.rs .log .tools input { flex:1; min-width:0; height:36px; }
  body.rs .log .ev { grid-template-columns:40px 8px 1fr; gap:10px; padding:12px 14px; }
  body.rs .log .ev .ds { grid-column:3; margin-top:-6px; color:var(--wapyt-muted); }
  body.rs .log .ev .who { display:none; }
  /* Settings */
  body.rs .st table, body.rs .st tbody, body.rs .st tr, body.rs .st td { display:block; width:auto; }
  body.rs .st tr:first-child { display:none; }
  body.rs .st tr { position:relative; padding:12px 14px; border-bottom:1px solid var(--wapyt-divider); }
  body.rs .st td, body.rs .st td:first-child, body.rs .st td:last-child { padding:3px 0; border:0; }
  body.rs .st td:first-child { padding-right:44px; }
  body.rs .st td:last-child { position:absolute; top:14px; right:14px; }
  body.rs .st td.m::before { content:"Applies to: "; }
  body.rs .st .intro, body.rs .st .foot { padding-left:14px; padding-right:14px; }
  body.rs .st .foot .status { width:100%; white-space:normal; }
  body.rs .st .foot .grow { display:none; }
  body.rs .st .foot .btn { flex:1; }
  body.rs .panel .field input { box-sizing:border-box; width:100%; }
}
"""





def header(title, show_import=False):
    button = '<button id="import-btn">+ Import dataset</button>' if show_import else ""
    small_button = '<button class="imp" id="m-import-btn">+ Import</button>' if show_import else ""
    return f"""
<div class="mbar">
  <button class="menu mdi mdi-menu" id="menu-btn" aria-label="Open menu"></button>
  <b>Dashboard</b>
  {small_button}
</div>
<div class="page-header">
  <div>
    <div class="crumb">Northgate Health Partners / Data Operations</div>
    <h1>{title}</h1>
    <div class="asof2">Data as of 2026-12-09 14:28</div>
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


def setup(window, active, title, show_import=False, responsive=False):
    """Add the theme, the sidebar and the header to a page."""
    if not js.document.querySelector("meta[name=viewport]"):
        meta = js.document.createElement("meta")
        meta.name = "viewport"
        meta.content = "width=device-width, initial-scale=1"
        js.document.head.appendChild(meta)
    js.document.body.classList.add(f"page-{active}")
    if responsive:
        js.document.body.classList.add("rs")
    style = js.document.createElement("style")
    style.textContent = THEME
    js.document.head.appendChild(style)
    window.set_theme("light")
    window.sidebar = window.add_sidebar("nav", SidebarConfig(title="Dashboard", items=NAV, active=active))
    window.sidebar.on_select(lambda p: go_to(p["id"]) if p["id"] != active else None)
    window.attach_html("header", header(title, show_import))
    if responsive:
        add_menu(window)


def add_menu(window):
    """Phone screens: the menu button opens the sidebar as a drawer."""
    scrim = js.document.createElement("div")
    scrim.className = "scrim"
    js.document.body.appendChild(scrim)
    close = js.document.createElement("button")
    close.className = "drawer-close mdi mdi-close"
    close.setAttribute("aria-label", "Close menu")
    head = js.document.querySelector(".wapyt-sidebar-header")
    if head:
        head.appendChild(close)

    def open_menu(_e=None):
        js.document.body.classList.add("menu-open")

    def close_menu(_e=None):
        js.document.body.classList.remove("menu-open")

    if not hasattr(window, "_proxies"):
        window._proxies = []

    def detail_changed(_records, _observer):
        if js.window.innerWidth > 1024:
            return
        cell = js.document.getElementById("wapyt-cell-el-detail")
        if cell and not cell.querySelector(".empty"):
            cell.scrollIntoView(js.Object.fromEntries([["behavior", "smooth"], ["block", "start"]]))

    detail = js.document.getElementById("wapyt-cell-el-detail")
    if detail:
        watcher = create_proxy(detail_changed)
        window._proxies.append(watcher)
        observer = js.MutationObserver.new(watcher)
        observer.observe(detail, js.Object.fromEntries([["childList", True], ["subtree", True]]))
        window._detail_observer = observer
    for element, handler in [(js.document.getElementById("menu-btn"), open_menu),
                             (scrim, close_menu), (close, close_menu)]:
        proxy = create_proxy(handler)
        window._proxies.append(proxy)
        element.addEventListener("click", proxy)


def on_click(window, element_id, handler):
    """Run a Python function when an HTML element is clicked."""
    proxy = create_proxy(lambda _e: handler())
    window._proxies.append(proxy)
    js.document.getElementById(element_id).addEventListener("click", proxy)
