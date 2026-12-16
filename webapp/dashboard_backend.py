import csv
import io
import json
import re
import random
from datetime import timedelta
from datetime import datetime
from pathlib import Path

from pytincture.dataclass import backend_for_frontend

# Imported datasets are saved here so they survive between calls and restarts.
SAVE_FILE = Path(__file__).resolve().parent.parent / "data" / "imports.json"
UPLOAD_DIR = SAVE_FILE.parent / "uploads"   # rows of datasets imported from a CSV file

DATASETS = [
    {"id": "DS-0148", "name": "Claims Processing", "source": "claims_2026_q4.csv",
     "records": 184206, "flagged": 2770, "status": "Validated", "updated": "2026-12-09 09:44"},
    {"id": "DS-0156", "name": "Billing Transactions", "source": "billing_txn_dec.csv",
     "records": 251907, "flagged": 12595, "status": "Needs review", "updated": "2026-12-09 08:52"},
    {"id": "DS-0143", "name": "Insurance Eligibility", "source": "eligibility_nightly.csv",
     "records": 96412, "flagged": 5978, "status": "Needs review", "updated": "2026-12-08 22:10"},
    {"id": "DS-0152", "name": "Referral Log", "source": "referrals_nov.csv",
     "records": 0, "flagged": 0, "status": "Error", "updated": "2026-12-08 17:30"},
    {"id": "DS-0121", "name": "Provider Directory", "source": "providers_npi_export.csv",
     "records": 12840, "flagged": 180, "status": "Validated", "updated": "2026-12-08 16:32"},
    {"id": "DS-0139", "name": "Appointment Scheduling", "source": "appointments_q4.csv",
     "records": 67204, "flagged": 1009, "status": "Validated", "updated": "2026-12-08 16:05"},
    {"id": "DS-0117", "name": "Lab Results", "source": "lab_results_nov.csv",
     "records": 41118, "flagged": 370, "status": "Validated", "updated": "2026-12-07 11:20"},
    {"id": "DS-0109", "name": "Pharmacy Orders", "source": "pharmacy_orders.csv",
     "records": 16124, "flagged": 122, "status": "Validated", "updated": "2026-12-06 15:48"},
]

ISSUES = {"Missing values": 8261, "Duplicate records": 7579, "Flagged for review": 7184}

ACTIVITY = [
    {"time": "12-09 09:44", "event": "Records validated", "dataset": "Claims Processing", "result": "181,436 valid"},
    {"time": "12-09 09:41", "event": "Dataset imported", "dataset": "Claims Processing", "result": "184,206 rows"},
    {"time": "12-09 08:52", "event": "Duplicate records detected", "dataset": "Billing Transactions", "result": "5,410 rows"},
    {"time": "12-09 08:15", "event": "Dataset exported", "dataset": "Provider Directory", "result": "provider_directory.csv"},
    {"time": "12-08 17:30", "event": "Import failed", "dataset": "Referral Log", "result": "Schema mismatch"},
    {"time": "12-08 16:05", "event": "Records validated", "dataset": "Appointment Scheduling", "result": "66,195 valid"},
]


# Extra details shown in the Datasets page's side panel.
DETAILS = {
    "DS-0156": {
        "columns": 14, "size": "38.2 MB",
        "checks": [["ok", "Required fields present", "Passed"],
                   ["err", "Duplicate records", "5,410 rows"],
                   ["warn", "Amount outside expected range", "7,185 rows"],
                   ["ok", "Date format (YYYY-MM-DD)", "Passed"]],
        "schema": [["claim_id", "string", "0%"], ["patient_id", "string", "0%"],
                   ["service_date", "date", "0.2%"], ["amount_billed", "decimal", "1.1%"],
                   ["payer_code", "string", "3.4%"]],
    },
}


def load_saved():
    saved = json.loads(SAVE_FILE.read_text()) if SAVE_FILE.exists() else {}
    for key, empty in (("datasets", []), ("activity", []), ("deleted", []), ("status", {}), ("fixes", {}),
                       ("exports", []), ("presets", []), ("settings", {})):
        saved.setdefault(key, empty)
    return saved


# The pages put saved text straight into HTML, so swap the characters that could form a tag or end an attribute.
UNSAFE = str.maketrans({"<": "‹", ">": "›", '"': "”", "'": "’"})


def safe_text(value):
    """Make every piece of text in a value safe to show to other visitors."""
    if isinstance(value, str):
        return value.translate(UNSAFE)
    if isinstance(value, dict):
        return {safe_text(k): safe_text(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [safe_text(v) for v in value]
    return value


def write_saved(saved):
    SAVE_FILE.parent.mkdir(exist_ok=True)
    SAVE_FILE.write_text(json.dumps(safe_text(saved), indent=2))


def all_datasets():
    saved = load_saved()
    result = []
    for d in saved["datasets"] + DATASETS:
        if d["id"] in saved["deleted"]:
            continue
        d = dict(d)
        d["status"] = saved["status"].get(d["id"], d["status"])
        result.append(d)
    return result


def all_activity():
    return load_saved()["activity"] + ACTIVITY


def log(saved, event, dataset, result, details=None):
    """Add an entry to Recent activity. `details` says exactly what changed, so it can be shown or undone."""
    now = datetime.now()
    saved["next_id"] = saved.get("next_id", 1) + 1
    saved["activity"].insert(0, {"id": f"a{saved['next_id']}", "time": now.strftime("%m-%d %H:%M"),
                                 "date": now.strftime("%Y-%m-%d"), "event": event, "dataset": dataset,
                                 "result": result, "details": details or {}})


# ---------- Records: each dataset gets a 120-row sample so the Records page has rows to show.
SAMPLE_SIZE = 120
AMOUNT_RANGE = (0, 25000)
PAYERS = ["AETNA", "BCBS", "CIGNA", "UHC", "MEDICARE", "MEDICAID"]
FIELDS = ["claim_id", "patient_id", "service_date", "payer_code", "amount_billed"]


def sample_rows(dataset):
    """Make the same sample rows for a dataset every time (seeded by its ID)."""
    if not dataset["records"]:
        return []
    rng = random.Random(dataset["id"])
    base = int(dataset["id"][3:]) * 10000
    start = datetime(2026, 12, 1)
    rows = []
    for n in range(1, SAMPLE_SIZE + 1):
        row = {"n": n, "claim_id": f"CLM-{base + n}", "patient_id": f"PT-{rng.randint(10000, 99999)}",
               "service_date": (start + timedelta(days=n // 30)).strftime("%Y-%m-%d"),
               "payer_code": rng.choice(PAYERS), "amount_billed": round(rng.uniform(40, 3000), 2)}
        if n % 17 == 3:
            row["payer_code"] = ""
        if n % 23 == 8:
            row["service_date"] = ""
        if n % 29 == 4:
            row["amount_billed"] = rng.choice([48250.0, -45.0, 31900.0])
        if n % 31 == 6:
            row.update({k: rows[-1][k] for k in FIELDS})
        rows.append(row)
    return rows


# ---------- Validation rules (edited on the Settings page)
DEFAULT_RULES = {
    "required": {"on": True, "fields": ["claim_id", "patient_id", "service_date", "payer_code"]},
    "range": {"on": True, "min": AMOUNT_RANGE[0], "max": AMOUNT_RANGE[1]},
    "date_fix": {"on": True},
    "duplicates": {"on": True},
    "future": {"on": False},
    "payers": {"on": False, "codes": list(PAYERS)},
}


def current_rules():
    saved_rules = load_saved()["settings"].get("rules", {})
    return {key: dict(default, **saved_rules.get(key, {})) for key, default in DEFAULT_RULES.items()}


def find_issue(row, seen_claims, rules=None):
    """Return (kind, field, message) for the first problem in a row, or None."""
    rules = rules or current_rules()
    if rules["duplicates"]["on"] and row["claim_id"] in seen_claims:
        return ("dup", "claim_id", f"Duplicate of row {seen_claims[row['claim_id']]}")
    if rules["required"]["on"]:
        for field in rules["required"]["fields"]:
            if field in row and not str(row[field]).strip():
                return ("warn", field, f"Missing {field}")
    if rules["payers"]["on"] and str(row["payer_code"]).strip() and row["payer_code"] not in rules["payers"]["codes"]:
        return ("warn", "payer_code", "Unknown payer_code")
    if rules["future"]["on"] and str(row["service_date"]) > datetime.now().strftime("%Y-%m-%d"):
        return ("err", "service_date", "Service date in the future")
    amount = row["amount_billed"]
    if rules["range"]["on"] and not float(rules["range"]["min"]) <= amount <= float(rules["range"]["max"]):
        return ("err", "amount_billed", "Amount out of range")
    return None


def stored_rows(dataset):
    """Rows of a dataset imported from a CSV file, or the generated sample for the others."""
    path = UPLOAD_DIR / f"{dataset['id']}.json"
    if path.exists():
        return json.loads(path.read_text())
    return sample_rows(dataset)


def dataset_records(dataset_id):
    """All rows for a dataset with saved fixes applied and issues worked out."""
    dataset = next((d for d in all_datasets() if d["id"] == dataset_id), None)
    if dataset is None:
        return None, []
    fixes = load_saved()["fixes"].get(dataset_id, {})
    rules = current_rules()
    seen, result = {}, []
    for row in stored_rows(dataset):
        fix = fixes.get(str(row["n"]), {})
        row.update(fix.get("values", {}))
        issue = find_issue(row, seen, rules)
        seen.setdefault(row["claim_id"], row["n"])
        row["state"] = fix.get("state", "")
        if row["state"] == "valid":
            issue = None
        row["issue"] = issue
        result.append(row)
    return dataset, result


def table_row(row):
    kind, field, text = row["issue"] or ("", "", "")
    out = {"id": str(row["n"]), "n": row["n"], "claim_id": row["claim_id"], "patient_id": row["patient_id"],
           "service_date": row["service_date"] or "—", "payer_code": row["payer_code"] or "—",
           "amount_billed": f"{row['amount_billed']:,.2f}", "amount_num": row["amount_billed"],
           "issue": text or ("Marked valid" if row["state"] == "valid" else ""),
           "issue_class": f"iss-{kind}" if kind else ("iss-ok" if row["state"] == "valid" else "")}
    for f in FIELDS:
        out[f"{f}_class"] = f"bad-{kind}" if field == f else ""
    return out


# ---------- Importing a CSV file
SYNONYMS = {
    "claim_id": ["claim_id", "claim", "order_id", "order", "id", "record_id"],
    "patient_id": ["patient_id", "patient", "member_id", "mrn"],
    "service_date": ["service_date", "date", "exam_date", "visit_date", "dos"],
    "payer_code": ["payer_code", "payer", "insurer", "plan"],
    "amount_billed": ["amount_billed", "amount", "charge", "charges", "billed", "cost"],
}
MAX_UPLOAD = 5_000_000  # characters


def read_csv(text):
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")))
    rows = [r for r in reader if any(cell.strip() for cell in r)]
    if not rows:
        raise ValueError("The file is empty.")
    header = [h.strip() for h in rows[0]]
    return header, rows[1:]


def guess_field(column):
    key = re.sub(r"[^a-z0-9]+", "_", column.lower()).strip("_")
    for field, names in SYNONYMS.items():
        if key in names:
            return field
    return ""


def clean_value(field, value):
    """Fix common format problems. Returns (clean value, whether it was changed)."""
    value = value.strip()
    if field == "service_date" and current_rules()["date_fix"]["on"]:
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
        if m:
            return f"{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}", True
    if field == "amount_billed":
        stripped = value.replace("$", "").replace(",", "")
        try:
            return float(stripped), stripped != value
        except ValueError:
            return None, False
    return value, False


def column_note(field, samples):
    if not field:
        return "skip", "Not imported"
    changed = sum(1 for v in samples if v.strip() and clean_value(field, v)[1])
    if field == "service_date" and changed:
        return "warn", "MM/DD/YYYY → YYYY-MM-DD"
    if field == "amount_billed" and changed:
        return "warn", '"$" and "," will be removed'
    return "ok", ""


def build_rows(header, body, mapping):
    """Turn CSV rows into dataset rows using the chosen column mapping."""
    index = {field: header.index(col) for col, field in mapping.items() if field and col in header}
    rows, fixed = [], 0
    for n, raw in enumerate(body, start=1):
        row = {"n": n}
        for field in FIELDS:
            value = raw[index[field]] if field in index and index[field] < len(raw) else ""
            clean, changed = clean_value(field, value)
            fixed += changed
            row[field] = clean if clean is not None else (0.0 if field == "amount_billed" else "")
            if field == "amount_billed" and clean is None and value.strip():
                row[field] = float("nan")
        if not row["claim_id"]:
            row["claim_id"] = f"ROW-{n}"
        rows.append(row)
    return rows, fixed


def check_rows(rows):
    rules = current_rules()
    seen, counts = {}, {"valid": 0, "warn": 0, "dup": 0, "err": 0}
    for row in rows:
        amount = row["amount_billed"]
        if amount != amount:  # not a number
            row["amount_billed"] = -1.0
        issue = find_issue(row, seen, rules)
        seen.setdefault(row["claim_id"], row["n"])
        counts[issue[0] if issue else "valid"] += 1
    return counts


# ---------- Analytics: spread each dataset's records over the days before it was last updated
COLUMN_ISSUES = [  # (column, dataset, issue kind, rows) for the built-in datasets
    ("amount_billed", "Billing Transactions", "err", 7185), ("claim_id", "Billing Transactions", "dup", 5410),
    ("payer_code", "Billing Transactions", "warn", 3406), ("member_id", "Insurance Eligibility", "warn", 2970),
    ("service_date", "Claims Processing", "warn", 368),
]
TODAY = datetime(2026, 12, 15)


def daily_series(dataset, days):
    """Records imported per day for one dataset over the last `days` days (oldest first)."""
    out = [[0, 0] for _ in range(days)]
    if not dataset["records"]:
        return out
    updated = datetime.strptime(dataset["updated"][:10], "%Y-%m-%d")
    if (UPLOAD_DIR / f"{dataset['id']}.json").exists():
        spread = {updated: 1.0}           # an uploaded file lands on one day
    else:
        # Demo history: two years of daily loads up to today, growing slowly, quieter at weekends.
        rng = random.Random(dataset["id"] + "days")
        weights = []
        for back in range(730):
            day = TODAY - timedelta(days=back)
            weekend = 0.45 if day.weekday() >= 5 else 1
            weights.append((day, (0.6 + rng.random()) * weekend * (1.6 - back / 730)))
        total = sum(w for _, w in weights)
        spread = {day: w / total for day, w in weights}
    share_flagged = dataset["flagged"] / dataset["records"]
    for day, share in spread.items():
        back = (TODAY - day).days
        if 0 <= back < days:
            rows = round(dataset["records"] * share)
            out[days - 1 - back][0] += rows
            out[days - 1 - back][1] += round(rows * share_flagged)
    return out


# ---------- Export Data
def export_rows(dataset_ids, rows="valid", include_excluded=False, columns=None, mask=False):
    """Collect the rows an export would contain, as a list of dicts (column -> value)."""
    columns = [c for c in (columns or FIELDS) if c in FIELDS]
    names = {d["id"]: d["name"] for d in all_datasets()}
    out = []
    for dataset_id in dataset_ids:
        if dataset_id not in names:
            continue
        _, records = dataset_records(dataset_id)
        for r in records:
            if r["state"] == "excluded" and not include_excluded:
                continue
            if rows == "valid" and r["issue"]:
                continue
            if rows == "flagged" and not r["issue"]:
                continue
            item = {"dataset": names[dataset_id]} if len(dataset_ids) > 1 else {}
            for c in columns:
                value = r[c]
                if c == "amount_billed":
                    value = f"{value:.2f}"
                if c == "patient_id" and mask and value:
                    value = f"PT-***{str(value)[-2:]}"
                item[c] = value
            out.append(item)
    return out


# ---------- Activity
KINDS = {"Dataset imported": "import", "Import failed": "fail", "Records validated": "valid",
         "Record updated": "fix", "Record excluded": "fix", "Record marked valid": "fix", "Record restored": "fix",
         "Change undone": "fix", "Dataset exported": "export", "Dataset deleted": "delete",
         "Duplicate records detected": "flag", "Settings changed": "valid"}
TABS = {"import": ("import", "fail"), "valid": ("valid", "flag"), "fix": ("fix",), "export": ("export",), "delete": ("delete",)}


def activity_entries():
    """Everything in the log, newest first, with its kind, date and who did it."""
    saved = load_saved()
    entries = []
    for i, a in enumerate(saved["activity"]):
        # Entries saved before this page existed have no id, date or details, so fill those in.
        entries.append(dict(a, id=a.get("id") or f"old{i}", who="You", kind=KINDS.get(a["event"], "fix"),
                            date=a.get("date") or f"2026-{a['time'][:5]}", details=a.get("details") or {},
                            undone=a.get("undone", False)))
    for i, a in enumerate(ACTIVITY):
        entries.append(dict(a, id=f"b{i}", who="System", kind=KINDS.get(a["event"], "import"),
                            date=f"2026-{a['time'][:5]}", details={}, undone=False))
    return entries


def day_label(date_text):
    day = datetime.strptime(date_text, "%Y-%m-%d").date()
    today = datetime.now().date()
    if day == today:
        return f"Today · {day.strftime('%a, %b %-d')}"
    if day == today - timedelta(days=1):
        return f"Yesterday · {day.strftime('%a, %b %-d')}"
    return day.strftime("%a, %b %-d")


@backend_for_frontend
class DashboardData:
    def datasets(self):
        datasets = all_datasets()
        rows = []
        for d in datasets:
            share = d["flagged"] / d["records"] * 100 if d["records"] else 0
            rows.append({
                "id": d["id"],
                "name": d["name"],
                "source": d["source"],
                "records": f"{d['records']:,}" if d["records"] else "—",
                "records_num": d["records"],
                "status": d["status"],
                "status_class": "st-" + d["status"].lower().replace(" ", "-"),
                "flagged": f"{share:.1f}%" if d["records"] else "No records loaded",
                "updated": d["updated"],
            })
        return rows

    def metrics(self):
        datasets = all_datasets()
        processed = [d for d in datasets if d["status"] != "Error"]
        total_records = sum(d["records"] for d in datasets)
        flagged = sum(d["flagged"] for d in datasets)
        return {
            "datasets": len(datasets),
            "validated_sets": sum(1 for d in datasets if d["status"] == "Validated"),
            "review_sets": sum(1 for d in datasets if d["status"] == "Needs review"),
            "error_sets": sum(1 for d in datasets if d["status"] == "Error"),
            "processed": len(processed),
            "records": total_records,
            "valid_records": total_records - flagged,
            "flagged_records": flagged,
        }

    def quality(self):
        datasets = all_datasets()
        total = sum(d["records"] for d in datasets)
        valid = total - sum(ISSUES.values())
        parts = [{"label": "Valid", "count": valid}] + [
            {"label": k, "count": v} for k, v in ISSUES.items()]
        for p in parts:
            p["share"] = round(p["count"] / total * 100, 1)
        return {"processed": sum(1 for d in datasets if d["records"]), "parts": parts,
                "note": "Highest issue rate: Insurance Eligibility, 6.2%. "
                        "Flagged records failed format or range checks."}

    def activity(self):
        return all_activity()[:6]

    def import_dataset(self, name: str, source: str, records: int):
        name, source = name.strip(), source.strip()
        if not name or not source.lower().endswith(".csv") or records < 0:
            return {"ok": False, "message": "Enter a name, a .csv file name and a record count."}
        saved = load_saved()
        everything = saved["datasets"] + DATASETS
        new_id = "DS-%04d" % (max(int(d["id"][3:]) for d in everything) + 1)
        saved["datasets"].insert(0, {"id": new_id, "name": name, "source": source, "records": records,
                                     "flagged": 0, "status": "Needs review",
                                     "updated": datetime.now().strftime("%Y-%m-%d %H:%M")})
        log(saved, "Dataset imported", name, f"{records:,} rows")
        write_saved(saved)
        return {"ok": True, "id": new_id}

    def dataset_detail(self, dataset_id: str):
        d = next((x for x in all_datasets() if x["id"] == dataset_id), None)
        if d is None:
            return None
        extra = DETAILS.get(dataset_id, {})
        flagged_share = d["flagged"] / d["records"] * 100 if d["records"] else 0
        if d["status"] == "Error":
            checks = [["err", "File could not be read", "Schema mismatch"]]
        else:
            checks = extra.get("checks") or [
                ["ok", "Required fields present", "Passed"],
                ["warn" if d["flagged"] else "ok", "Values within expected range",
                 f"{d['flagged']:,} rows" if d["flagged"] else "Passed"],
                ["ok", "Date format (YYYY-MM-DD)", "Passed"]]
        return {
            "id": d["id"], "name": d["name"], "source": d["source"], "status": d["status"],
            "updated": d["updated"], "records": f"{d['records']:,}" if d["records"] else "—",
            "flagged": f"{d['flagged']:,}", "flagged_share": f"{flagged_share:.1f}%",
            "columns": extra.get("columns", "—"), "size": extra.get("size", "—"),
            "checks": checks, "schema": extra.get("schema", []),
        }

    def revalidate(self, dataset_ids: list):
        saved = load_saved()
        names = {d["id"]: d for d in all_datasets()}
        for dataset_id in dataset_ids:
            d = names.get(dataset_id)
            if d is None or d["status"] == "Error":
                continue
            before = d["status"]
            if d["flagged"] == 0:
                saved["status"][dataset_id] = "Validated"
            log(saved, "Records validated", d["name"], f"{d['records'] - d['flagged']:,} valid",
                {"kind": "validate", "dataset_id": dataset_id, "before": before,
                 "after": saved["status"].get(dataset_id, before)})
        write_saved(saved)
        return {"ok": True}

    def delete_datasets(self, dataset_ids: list):
        saved = load_saved()
        names = {d["id"]: d["name"] for d in all_datasets()}
        for dataset_id in dataset_ids:
            if dataset_id in names and dataset_id not in saved["deleted"]:
                saved["deleted"].append(dataset_id)
                log(saved, "Dataset deleted", names[dataset_id], dataset_id, {"kind": "delete", "dataset_id": dataset_id})
        write_saved(saved)
        return {"ok": True, "deleted": len(dataset_ids)}

    # ---------- Records page
    def dataset_list(self):
        return [{"id": d["id"], "name": d["name"], "records": d["records"]} for d in all_datasets()]

    def records(self, dataset_id: str, show: str = "all"):
        dataset, rows = dataset_records(dataset_id)
        if dataset is None:
            return None
        live = [r for r in rows if r["state"] != "excluded"]
        kinds = {"valid": lambda r: r["issue"] is None, "warn": lambda r: r["issue"] and r["issue"][0] == "warn",
                 "dup": lambda r: r["issue"] and r["issue"][0] == "dup", "err": lambda r: r["issue"] and r["issue"][0] == "err"}
        counts = {"all": len(live), "excluded": len(rows) - len(live)}
        counts.update({k: sum(1 for r in live if test(r)) for k, test in kinds.items()})
        if show == "excluded":
            chosen = [r for r in rows if r["state"] == "excluded"]
        elif show in kinds:
            chosen = [r for r in live if kinds[show](r)]
        else:
            chosen = live
        uploaded = (UPLOAD_DIR / f"{dataset['id']}.json").exists()
        return {"dataset": {"id": dataset["id"], "name": dataset["name"], "records": f"{dataset['records']:,}",
                            "status": dataset["status"], "uploaded": uploaded},
                "counts": counts, "rows": [table_row(r) for r in chosen]}

    def record(self, dataset_id: str, n: int):
        dataset, rows = dataset_records(dataset_id)
        row = next((r for r in rows if r["n"] == int(n)), None)
        if row is None:
            return None
        kind, field, text = row["issue"] or ("", "", "")
        explain = ""
        if kind == "err" and field == "amount_billed":
            explain = (f"amount_billed is {row['amount_billed']:,.2f}. The expected range for this dataset is "
                       f"{float(current_rules()['range']['min']):,.2f} – {float(current_rules()['range']['max']):,.2f}.")
        elif kind == "err":
            explain = f"service_date is {row['service_date']}, which is after today."
        elif kind == "warn" and text.startswith("Unknown"):
            explain = f"payer_code {row['payer_code']} is not in the list of known payers (see Settings)."
        elif kind == "warn":
            explain = f"{field} is empty. Every record needs a value here."
        elif kind == "dup":
            explain = f"This row has the same claim_id as an earlier row ({text.lower()})."
        fix = load_saved()["fixes"].get(dataset_id, {}).get(str(row["n"]), {})
        history = list(reversed(fix.get("history", []))) + [["12-09 08:41", f"Imported from {dataset['source']}"]]
        return {"n": row["n"], "dataset": dataset["name"], "dataset_id": dataset_id,
                "fields": [[f, row[f] if f != "amount_billed" else f"{row[f]:,.2f}"] for f in FIELDS],
                "issue": {"kind": kind, "field": field, "text": text, "explain": explain} if kind else None,
                "state": row["state"], "history": history}

    def _fix(self, dataset_id, n, change, history_text, details=None, event="Record updated"):
        saved = load_saved()
        fix = saved["fixes"].setdefault(dataset_id, {}).setdefault(str(int(n)), {})
        change(fix)
        fix.setdefault("history", []).append([datetime.now().strftime("%m-%d %H:%M"), history_text])
        name = next((d["name"] for d in all_datasets() if d["id"] == dataset_id), dataset_id)
        details = dict(details or {}, dataset_id=dataset_id, n=int(n))
        log(saved, event, name, f"Row {n} · {history_text}", details)
        write_saved(saved)
        return {"ok": True}

    def update_record(self, dataset_id: str, n: int, field: str, value: str):
        if field not in FIELDS:
            return {"ok": False, "message": "Unknown field."}
        value = value.strip()
        if field == "amount_billed":
            try:
                value = float(value.replace(",", "").replace("$", ""))
            except ValueError:
                return {"ok": False, "message": "Enter a number for amount_billed."}
        _, rows = dataset_records(dataset_id)
        row = next((r for r in rows if r["n"] == int(n)), None)
        before = row[field] if row else ""
        issue = row["issue"][2] if row and row["issue"] else ""
        shown = lambda v: f"{v:,.2f}" if isinstance(v, float) else (v or "—")
        return self._fix(dataset_id, n, lambda f: f.setdefault("values", {}).update({field: value}),
                         f"{field} {shown(before)} → {shown(value)}",
                         {"kind": "edit", "field": field, "before": before, "after": value, "issue": issue})

    def set_record_state(self, dataset_id: str, n: int, state: str):
        if state not in ("valid", "excluded", ""):
            return {"ok": False, "message": "Unknown state."}
        text = {"valid": "Marked as valid", "excluded": "Excluded from dataset", "": "Restored"}[state]
        event = {"valid": "Record marked valid", "excluded": "Record excluded", "": "Record restored"}[state]
        _, rows = dataset_records(dataset_id)
        row = next((r for r in rows if r["n"] == int(n)), None)
        issue = row["issue"][2] if row and row["issue"] else ""
        before = row["state"] if row else ""
        return self._fix(dataset_id, n, lambda f: f.update({"state": state}), text + (f" ({issue})" if issue else ""),
                         {"kind": "state", "before": before, "after": state, "issue": issue}, event=event)

    # ---------- Import Data page
    def analyze_csv(self, file_name: str, text: str):
        if len(text) > MAX_UPLOAD:
            return {"ok": False, "message": "That file is too big for this demo (limit about 5 MB)."}
        if not file_name.lower().endswith(".csv"):
            return {"ok": False, "message": "Please choose a .csv file."}
        try:
            header, body = read_csv(text)
        except (ValueError, csv.Error) as exc:
            return {"ok": False, "message": f"Could not read the file: {exc}"}
        columns, used = [], set()
        for i, col in enumerate(header):
            samples = [r[i] for r in body[:50] if i < len(r)]
            field = guess_field(col)
            if field in used:
                field = ""
            used.add(field)
            kind, note = column_note(field, samples)
            columns.append({"column": col, "sample": next((v for v in samples if v.strip()), ""),
                            "field": field, "kind": kind, "note": note})
        name = re.sub(r"[_\-]+", " ", file_name.rsplit(".", 1)[0]).strip().title()
        return {"ok": True, "file_name": file_name, "rows": len(body), "columns": columns,
                "size": f"{len(text.encode()) / 1024:,.0f} KB", "suggested_name": name,
                "fields": FIELDS}

    def column_status(self, field: str, samples: list):
        kind, note = column_note(field, samples)
        return {"kind": kind, "note": note}

    def validate_csv(self, text: str, mapping: dict):
        header, body = read_csv(text)
        missing = [f for f in ("claim_id", "amount_billed") if f not in mapping.values()]
        rows, fixed = build_rows(header, body, mapping)
        counts = check_rows(rows)
        return {"rows": len(rows), "counts": counts, "fixed": fixed, "missing_fields": missing}

    def import_csv(self, name: str, file_name: str, text: str, mapping: dict):
        name = name.strip()
        if not name:
            return {"ok": False, "message": "Give the dataset a name."}
        if len(text) > MAX_UPLOAD:
            return {"ok": False, "message": "That file is too big for this demo (limit about 5 MB)."}
        header, body = read_csv(text)
        rows, _fixed = build_rows(header, body, mapping)
        counts = check_rows(rows)
        flagged = len(rows) - counts["valid"]
        saved = load_saved()
        everything = saved["datasets"] + DATASETS
        new_id = "DS-%04d" % (max(int(d["id"][3:]) for d in everything) + 1)
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        (UPLOAD_DIR / f"{new_id}.json").write_text(json.dumps(safe_text(rows)))
        saved["datasets"].insert(0, {"id": new_id, "name": name, "source": file_name, "records": len(rows),
                                     "flagged": flagged, "status": "Needs review" if flagged else "Validated",
                                     "updated": datetime.now().strftime("%Y-%m-%d %H:%M")})
        log(saved, "Dataset imported", name, f"{len(rows):,} rows")
        write_saved(saved)
        return {"ok": True, "id": new_id, "rows": len(rows), "flagged": flagged}

    def recent_imports(self):
        items = [a for a in all_activity() if a["event"] in ("Dataset imported", "Import failed")]
        return items[:5]

    # ---------- Analytics page
    def analytics(self, days: int = 30, dataset_id: str = ""):
        days = max(1, min(int(days), 365))  # the demo history covers two years
        datasets = [d for d in all_datasets() if not dataset_id or d["id"] == dataset_id]
        both = [[0, 0] for _ in range(days * 2)]
        for d in datasets:
            for i, (rows, flagged) in enumerate(daily_series(d, days * 2)):
                both[i][0] += rows
                both[i][1] += flagged
        before, now = both[:days], both[days:]
        rec, prev_rec = sum(r for r, _ in now), sum(r for r, _ in before)
        flag, prev_flag = sum(f for _, f in now), sum(f for _, f in before)
        rate = (rec - flag) / rec * 100 if rec else 0
        prev_rate = (prev_rec - prev_flag) / prev_rec * 100 if prev_rec else 0
        saved = load_saved()
        start = (TODAY - timedelta(days=days - 1))
        fixes = 0
        for ds_id, rows in saved["fixes"].items():
            if dataset_id and ds_id != dataset_id:
                continue
            for fix in rows.values():
                fixes += len(fix.get("history", []))
        change = lambda a, b: f"{(a - b) / b * 100:+.1f}%" if b else "new"
        labels = [(start + timedelta(days=i)).strftime("%b %-d") for i in range(days)]

        issues = {"warn": 0, "dup": 0, "err": 0}
        names = {d["name"] for d in datasets}
        columns = [c for c in COLUMN_ISSUES if c[1] in names]
        for d in datasets:
            if (UPLOAD_DIR / f"{d['id']}.json").exists():
                _, rows = dataset_records(d["id"])
                for r in rows:
                    if r["issue"] and r["state"] != "excluded":
                        issues[r["issue"][0]] += 1
                        columns.append((r["issue"][1], d["name"], r["issue"][0], 1))
        base = {"warn": ISSUES["Missing values"], "dup": ISSUES["Duplicate records"], "err": ISSUES["Flagged for review"]}
        builtin_share = sum(d["flagged"] for d in datasets if not (UPLOAD_DIR / f"{d['id']}.json").exists()) / max(1, sum(ISSUES.values()))
        for k in issues:
            issues[k] += round(base[k] * min(1, builtin_share))
        merged = {}
        for col, ds, kind, n in columns:
            key = (col, ds, kind)
            merged[key] = merged.get(key, 0) + n
        top = sorted(([c, ds, k, n] for (c, ds, k), n in merged.items()), key=lambda x: -x[3])[:5]

        rates = []
        for d in all_datasets():
            r = (d["records"] - d["flagged"]) / d["records"] * 100 if d["records"] else None
            rates.append({"id": d["id"], "name": d["name"], "rate": r, "records": d["records"]})
        rates.sort(key=lambda x: -1 if x["rate"] is None else x["rate"], reverse=True)

        return {
            "range": f"{labels[0]} – {labels[-1]}, {TODAY.year}",
            "kpis": [
                ["Records processed", f"{rec:,}", f"{change(rec, prev_rec)} vs previous {days} days"],
                ["Validation pass rate", f"{rate:.1f}%", f"{round(rate - prev_rate, 1) + 0.0:+.1f} pts"],
                ["Issues found", f"{flag:,}", f"{change(flag, prev_flag)} vs previous {days} days"],
                ["Records fixed", f"{fixes:,}", "edits, marks and exclusions"],
            ],
            "series": [{"label": labels[i], "valid": r - f, "flagged": f} for i, (r, f) in enumerate(now)],
            "issues": issues,
            "top_columns": top,
            "rates": rates,
            "datasets": [{"id": d["id"], "name": d["name"]} for d in all_datasets()],
        }

    # ---------- Export Data page
    def export_options(self):
        result = []
        for d in all_datasets():
            _, records = dataset_records(d["id"])
            uploaded = (UPLOAD_DIR / f"{d['id']}.json").exists()
            result.append({"id": d["id"], "name": d["name"], "status": d["status"], "rows": len(records),
                           "uploaded": uploaded})
        return {"datasets": result, "columns": FIELDS}

    def export_preview(self, dataset_ids: list, rows: str = "valid", include_excluded: bool = False,
                       columns: list = None, mask: bool = False):
        data = export_rows(dataset_ids, rows, include_excluded, columns, mask)
        counts = {}
        for kind in ("all", "valid", "flagged"):
            counts[kind] = len(export_rows(dataset_ids, kind, include_excluded, ["claim_id"]))
        return {"rows": len(data), "counts": counts, "preview": data[:4]}

    def export_data(self, dataset_ids: list, rows: str, include_excluded: bool, columns: list, mask: bool,
                    fmt: str, file_name: str):
        data = export_rows(dataset_ids, rows, include_excluded, columns, mask)
        if not data:
            return {"ok": False, "message": "Nothing to export with these settings."}
        if fmt == "json":
            content = json.dumps(data, indent=2)
        else:
            buffer = io.StringIO()
            writer = csv.DictWriter(buffer, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
            content = buffer.getvalue()
        saved = load_saved()
        names = ", ".join(d["name"] for d in all_datasets() if d["id"] in dataset_ids)
        saved["exports"].insert(0, {"file": file_name, "rows": len(data), "format": fmt.upper(),
                                    "time": datetime.now().strftime("%m-%d %H:%M"),
                                    "settings": {"dataset_ids": dataset_ids, "rows": rows,
                                                 "include_excluded": include_excluded, "columns": columns,
                                                 "mask": mask, "fmt": fmt, "file_name": file_name}})
        saved["exports"] = saved["exports"][:20]
        log(saved, "Dataset exported", names, f"{file_name} · {len(data):,} rows")
        write_saved(saved)
        return {"ok": True, "content": content, "file_name": file_name, "rows": len(data)}

    def export_history(self):
        saved = load_saved()
        return {"exports": saved["exports"][:5], "presets": saved["presets"]}

    def save_preset(self, name: str, settings: dict):
        name = name.strip()
        if not name:
            return {"ok": False, "message": "Give the preset a name."}
        saved = load_saved()
        saved["presets"] = [p for p in saved["presets"] if p["name"] != name]
        saved["presets"].insert(0, {"name": name, "settings": settings})
        write_saved(saved)
        return {"ok": True}

    # ---------- Activity page
    def activity_log(self, kind: str = "all", search: str = "", days: int = 7):
        entries = activity_entries()
        if days:
            first = (datetime.now() - timedelta(days=int(days) - 1)).strftime("%Y-%m-%d")
            entries = [e for e in entries if e["date"] >= first]
        counts = {"all": len(entries)}
        counts.update({tab: sum(1 for e in entries if e["kind"] in kinds) for tab, kinds in TABS.items()})
        if kind in TABS:
            entries = [e for e in entries if e["kind"] in TABS[kind]]
        if search.strip():
            words = search.lower()
            entries = [e for e in entries if words in f"{e['event']} {e['dataset']} {e['result']}".lower()]
        entries.sort(key=lambda e: (e["date"], e["time"]), reverse=True)
        groups = []
        for e in entries:
            label = day_label(e["date"])
            if not groups or groups[-1]["label"] != label:
                groups.append({"label": label, "events": []})
            groups[-1]["events"].append({k: e[k] for k in ("id", "time", "event", "dataset", "result", "who", "kind", "undone")})
        return {"groups": groups, "counts": counts, "shown": len(entries)}

    def activity_detail(self, activity_id: str):
        e = next((x for x in activity_entries() if x["id"] == activity_id), None)
        if e is None:
            return None
        d = e["details"]
        where = [["Dataset", e["dataset"]]]
        if d.get("dataset_id"):
            where.append(["Dataset ID", d["dataset_id"]])
        if "n" in d:
            where.append(["Record", f"Row {d['n']}"])
        if d.get("issue"):
            where.append(["Issue before", d["issue"]])
        change = None
        if d.get("kind") == "edit":
            show = lambda v: f"{v:,.2f}" if isinstance(v, (int, float)) else (v or "—")
            change = {"field": d["field"], "before": show(d["before"]), "after": show(d["after"])}
        elif d.get("kind") in ("state", "validate"):
            names = {"": "Active", "valid": "Marked valid", "excluded": "Excluded"}
            change = {"field": "status" if d["kind"] == "validate" else "record",
                      "before": names.get(d["before"], d["before"]), "after": names.get(d["after"], d["after"])}
        week_start = (datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d")
        week = [x for x in activity_entries() if x["date"] >= week_start]
        undoable = d.get("kind") in ("edit", "state", "delete", "validate") and not e["undone"]
        return {"id": e["id"], "event": e["event"], "when": f"{day_label(e['date'])} · {e['time'][6:]}", "who": e["who"],
                "result": e["result"], "where": where, "change": change, "undoable": undoable, "undone": e["undone"],
                "open": {"page": "records", "dataset": d.get("dataset_id")} if d.get("dataset_id") else None,
                "week": {tab: sum(1 for x in week if x["kind"] in kinds) for tab, kinds in TABS.items()}}

    def undo_activity(self, activity_id: str):
        saved = load_saved()
        entry = next((a for a in saved["activity"] if a.get("id") == activity_id), None)
        if entry is None or entry.get("undone"):
            return {"ok": False, "message": "This can't be undone."}
        d = entry.get("details", {})
        if d.get("kind") == "edit":
            fix = saved["fixes"].get(d["dataset_id"], {}).get(str(d["n"]), {})
            values = fix.setdefault("values", {})
            values[d["field"]] = d["before"]
            fix.setdefault("history", []).append([datetime.now().strftime("%m-%d %H:%M"), f"Undid change to {d['field']}"])
        elif d.get("kind") == "state":
            fix = saved["fixes"].get(d["dataset_id"], {}).get(str(d["n"]), {})
            fix["state"] = d["before"]
            fix.setdefault("history", []).append([datetime.now().strftime("%m-%d %H:%M"), "Undid status change"])
        elif d.get("kind") == "delete":
            saved["deleted"] = [x for x in saved["deleted"] if x != d["dataset_id"]]
        elif d.get("kind") == "validate":
            if d["before"] != d["after"]:
                saved["status"][d["dataset_id"]] = d["before"]
        else:
            return {"ok": False, "message": "This can't be undone."}
        entry["undone"] = True
        log(saved, "Change undone", entry["dataset"], f"Undid: {entry['event'].lower()}", {"kind": "undo", "of": activity_id})
        write_saved(saved)
        return {"ok": True}

    # ---------- Settings page
    def get_settings(self):
        saved = load_saved()
        general = dict({"workspace": "Northgate Health Partners", "team": "Data Operations",
                        "timezone": "America/New_York (UTC−05:00)"}, **saved["settings"].get("general", {}))
        notify = dict({"import_failed": True, "daily_summary": True, "weekly_report": False},
                      **saved["settings"].get("notify", {}))
        return {"rules": current_rules(), "general": general, "notify": notify, "fields": FIELDS}

    def rules_impact(self, rules: dict):
        """How many sample and imported rows each set of rules would flag: (now, with these rules)."""
        def flagged(r):
            total = 0
            for d in all_datasets():
                seen = {}
                for row in stored_rows(d):
                    if find_issue(row, seen, r):
                        total += 1
                    seen.setdefault(row["claim_id"], row["n"])
            return total
        return {"now": flagged(current_rules()), "proposed": flagged(rules)}

    def save_settings(self, rules: dict, general: dict, notify: dict):
        rng = rules.get("range", {})
        try:
            low, high = float(rng.get("min", 0)), float(rng.get("max", 0))
        except (TypeError, ValueError):
            return {"ok": False, "message": "The amount range must be two numbers."}
        if low >= high:
            return {"ok": False, "message": "The lowest amount must be below the highest."}
        saved = load_saved()
        changed = [k for k in DEFAULT_RULES if rules.get(k) != current_rules()[k]]
        saved["settings"].update({"rules": rules, "general": general, "notify": notify})
        if changed:
            log(saved, "Settings changed", "All datasets", "Rules: " + ", ".join(changed))
        write_saved(saved)
        return {"ok": True}

    def reset_demo_data(self):
        """Remove every import, fix, export, setting and activity entry, back to the original demo."""
        if UPLOAD_DIR.exists():
            for f in UPLOAD_DIR.glob("*.json"):
                f.unlink()
        if SAVE_FILE.exists():
            SAVE_FILE.unlink()
        return {"ok": True}
