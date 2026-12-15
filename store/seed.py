"""Fill the database with the demo data from the Overview design.

Run from the project root:  uv run python -m store.seed
"""

from .db import DB_PATH, connect, init_db

# code, name, source file, status, total, missing, duplicate, flagged, updated, error
DATASETS = [
    ("DS-0148", "Claims Processing", "claims_2026_q4.csv", "validated",
     184206, 1100, 900, 770, "2026-12-09 09:44", None),
    ("DS-0156", "Billing Transactions", "billing_txn_dec.csv", "needs_review",
     251907, 4000, 5410, 3185, "2026-12-09 08:52", None),
    ("DS-0143", "Insurance Eligibility", "eligibility_nightly.csv", "needs_review",
     96412, 2500, 800, 2678, "2026-12-08 22:10", None),
    ("DS-0152", "Referral Log", "referrals_nov.csv", "error",
     0, 0, 0, 0, "2026-12-08 17:30", "Schema mismatch"),
    ("DS-0121", "Provider Directory", "providers_npi_export.csv", "validated",
     12840, 100, 40, 40, "2026-12-08 16:32", None),
    ("DS-0139", "Appointment Scheduling", "appointments_q4.csv", "validated",
     67204, 380, 220, 409, "2026-12-08 16:05", None),
    ("DS-0131", "Lab Results", "lab_results_dec.csv", "validated",
     38118, 120, 120, 60, "2026-12-08 15:20", None),
    ("DS-0127", "Pharmacy Orders", "pharmacy_orders_nov.csv", "validated",
     19124, 61, 89, 42, "2026-12-07 11:48", None),
]

# occurred_at, event, dataset code, result
ACTIVITY = [
    ("2026-12-09 09:44", "Records validated", "DS-0148", "181,436 valid"),
    ("2026-12-09 09:41", "Dataset imported", "DS-0148", "184,206 rows"),
    ("2026-12-09 08:52", "Duplicate records detected", "DS-0156", "5,410 rows"),
    ("2026-12-09 08:15", "Dataset exported", "DS-0121", "provider_directory.csv"),
    ("2026-12-08 17:30", "Import failed", "DS-0152", "Schema mismatch"),
    ("2026-12-08 16:05", "Records validated", "DS-0139", "66,195 valid"),
]


def seed(conn):
    for table in ("activity_events", "validation_results", "records", "datasets"):
        conn.execute(f"DELETE FROM {table}")

    ids = {}
    for code, name, source, status, total, miss, dup, flag, updated, err in DATASETS:
        valid = total - miss - dup - flag
        cur = conn.execute(
            """INSERT INTO datasets (code, name, source_file, status, total_records,
               valid_records, missing_values, duplicate_records, flagged_records,
               last_updated, error_message)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (code, name, source, status, total, valid, miss, dup, flag, updated, err),
        )
        ids[code] = cur.lastrowid
        if total:
            conn.execute(
                """INSERT INTO validation_results (dataset_id, run_at, total_records,
                   valid_records, missing_values, duplicate_records, flagged_records)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (cur.lastrowid, updated, total, valid, miss, dup, flag),
            )

    for occurred, event, code, result in ACTIVITY:
        conn.execute(
            "INSERT INTO activity_events (occurred_at, event, dataset_id, result) "
            "VALUES (?, ?, ?, ?)",
            (occurred, event, ids[code], result),
        )
    conn.commit()


def summary(conn):
    row = conn.execute(
        """SELECT COUNT(*) AS datasets,
                  SUM(total_records) AS total,
                  SUM(valid_records) AS valid,
                  SUM(missing_values) AS missing,
                  SUM(duplicate_records) AS dup,
                  SUM(flagged_records) AS flagged,
                  SUM(status = 'validated') AS validated,
                  SUM(status = 'needs_review') AS review,
                  SUM(status = 'error') AS errors,
                  SUM(total_records > 0) AS processed
           FROM datasets"""
    ).fetchone()
    return dict(row)


if __name__ == "__main__":
    conn = connect()
    init_db(conn)
    seed(conn)
    s = summary(conn)
    print(f"Database: {DB_PATH}")
    print(f"Datasets: {s['datasets']} ({s['validated']} validated, "
          f"{s['review']} to review, {s['errors']} error)")
    print(f"Total records: {s['total']:,} across {s['processed']} processed datasets")
    print(f"Valid: {s['valid']:,} ({s['valid'] / s['total']:.1%})")
    print(f"Requiring review: {s['total'] - s['valid']:,}")
    print(f"Missing {s['missing']:,} / duplicates {s['dup']:,} / flagged {s['flagged']:,}")
    conn.close()
