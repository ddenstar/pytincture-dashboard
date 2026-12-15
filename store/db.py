"""SQLite connection and schema for the dashboard."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "dashboard.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS datasets (
    id               INTEGER PRIMARY KEY,
    code             TEXT NOT NULL UNIQUE,
    name             TEXT NOT NULL,
    source_file      TEXT NOT NULL,
    status           TEXT NOT NULL
                     CHECK (status IN ('validated', 'needs_review', 'error')),
    total_records    INTEGER NOT NULL DEFAULT 0,
    valid_records    INTEGER NOT NULL DEFAULT 0,
    missing_values   INTEGER NOT NULL DEFAULT 0,
    duplicate_records INTEGER NOT NULL DEFAULT 0,
    flagged_records  INTEGER NOT NULL DEFAULT 0,
    last_updated     TEXT NOT NULL,
    error_message    TEXT
);

CREATE TABLE IF NOT EXISTS records (
    id          INTEGER PRIMARY KEY,
    dataset_id  INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    row_number  INTEGER NOT NULL,
    data        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'valid'
                CHECK (status IN ('valid', 'missing', 'duplicate', 'flagged')),
    issue       TEXT
);
CREATE INDEX IF NOT EXISTS idx_records_dataset ON records(dataset_id, status);

CREATE TABLE IF NOT EXISTS validation_results (
    id                INTEGER PRIMARY KEY,
    dataset_id        INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    run_at            TEXT NOT NULL,
    total_records     INTEGER NOT NULL,
    valid_records     INTEGER NOT NULL,
    missing_values    INTEGER NOT NULL,
    duplicate_records INTEGER NOT NULL,
    flagged_records   INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_events (
    id           INTEGER PRIMARY KEY,
    occurred_at  TEXT NOT NULL,
    event        TEXT NOT NULL,
    dataset_id   INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    result       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_activity_time ON activity_events(occurred_at DESC);
"""


def connect(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    conn.executescript(SCHEMA)
    conn.commit()
