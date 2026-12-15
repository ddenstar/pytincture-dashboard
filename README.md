# Dashboard

A data operations dashboard built entirely in Python with [Pytincture](https://github.com/pytincture/pytincture) and the [wapyt](https://github.com/WAwesome-AI/wa_pytincture_widgetset) widget set. There's no JavaScript framework: the pages are Python that runs in the browser through Pyodide, and the backend is Python on the server.

You can import CSV files, check them against data-quality rules, fix bad records, look at trends, and export clean data.

## Pages

| Page | What it does |
|---|---|
| **Overview** | Key metrics, a dataset table with status tabs, data-quality summary, recent activity |
| **Datasets** | Every dataset with filters, bulk actions, a detail panel, re-validate, export and delete |
| **Records** | Row-level view of one dataset; flagged rows are highlighted and can be edited, marked valid or excluded |
| **Import data** | A 4-step wizard: upload a CSV, map the columns, review validation, confirm |
| **Analytics** | Records and issue trends over 7 days, 30 days, 90 days or a year, with a CSV report download |
| **Export data** | Choose a dataset, columns and format (CSV or JSON), preview, download, and save presets |
| **Activity** | A searchable log of every import, edit and export, with before/after details and undo |
| **Settings** | Turn validation rules on or off and adjust their limits, with a live preview of their impact |

## How it works

- `service.py` starts the app with Pytincture's `create_app`. Each file in `webapp/` becomes a page at `/<name>/`.
- Each page is a `MainWindow` subclass that builds its layout with wapyt widgets: sidebar, data tables, forms, modals and toasts.
- `webapp/dashboard_backend.py` holds the `DashboardData` class, marked `@backend_for_frontend`. It runs on the server. In the browser, pages call it through an automatic stand-in (`DashboardData().datasets_async()` and so on).
- Imports, record fixes, settings and the activity log are saved to `data/imports.json` (this file is not committed).
- `webapp/shell.py` holds the shared theme, the sidebar and navigation.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Python 3.13.

```bash
git clone https://github.com/ddenstar/pytincture-dashboard.git
cd pytincture-dashboard
uv sync
uv run uvicorn service:app --reload --port 8070
```

Open http://localhost:8070. The first load takes a few seconds while Pyodide downloads.

To try an import, use `samples/radiology_orders_dec.csv` on the Import data page.

## Notes

- The eight built-in datasets are demo data. The Records page shows a 120-row sample of each one.
- Analytics history before your own imports is generated demo data.
- Notification settings are saved but don't send email yet.
- Next step: a mobile layout.

## Stack

Python 3.13 · Pytincture 1.1.0 · wapyt 0.3.2 · Pyodide · FastAPI / Uvicorn · uv · designed in Figma first
